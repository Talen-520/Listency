import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from starlette.requests import Request
from twilio.request_validator import RequestValidator

from voice_agent import main
from voice_agent.config.env_store import EnvStore
from voice_agent.storage.database import Database
from voice_agent.core.voice_preview import VoicePreviewService


class ReleaseTests(unittest.IsolatedAsyncioTestCase):
    async def test_retired_phone_provider_is_disabled_and_has_no_routes(self):
        with tempfile.TemporaryDirectory() as root:
            store = EnvStore(Path(root) / ".env", Path(root) / ".env.example")
            store.path.write_text("PHONE_PROVIDER=telnyx\nTELNYX_API_KEY=old-secret\nPHONE_LAST_PROVISIONED_URL=https://old.example\n")
            public = store.read_public()
            self.assertEqual(public["PHONE_PROVIDER"], "none")
            self.assertEqual(public["PHONE_LAST_PROVISIONED_URL"], "")
            self.assertNotIn("TELNYX_API_KEY", public)
            with self.assertRaises(ValueError):
                main.EnvUpdate(phone_provider="telnyx")
            self.assertFalse(any("telnyx" in route.path for route in main.app.routes))

    async def test_changed_number_stops_recovery_and_invalidates_provisioning(self):
        with tempfile.TemporaryDirectory() as root:
            store = EnvStore(Path(root) / ".env", Path(root) / ".env.example")
            store.write({"PHONE_PROVIDER": "twilio", "TWILIO_PHONE_NUMBER_SID": "PNold",
                         "PHONE_LAST_PROVISIONED_URL": "https://old.example"})
            with patch.object(main, "env_store", store), patch.object(main.phone_manager, "stop_connection") as stop:
                await main.patch_config(main.EnvUpdate(phone_transfer_target="+15551234567"))
                stop.assert_not_awaited()
                await main.patch_config(main.EnvUpdate(twilio_phone_number="+15551234568"))
                stop.assert_awaited_once()
                self.assertEqual(store.read()["PHONE_LAST_PROVISIONED_URL"], "")
                self.assertEqual(store.read()["TWILIO_PHONE_NUMBER_SID"], "")

    async def test_settings_section_saves_leave_other_fields_untouched(self):
        with tempfile.TemporaryDirectory() as root:
            store = EnvStore(Path(root) / ".env", Path(root) / ".env.example")
            store.write({"TWILIO_AUTH_TOKEN": "existing", "PHONE_PROVIDER": "twilio",
                         "PHONE_TRANSFER_TARGET": "+15551234567", "OPENAI_API_KEY": "keep"})
            with patch.object(main, "env_store", store):
                await main.patch_config(main.EnvUpdate(default_realtime_provider="gemini", openai_api_key=""))
                self.assertEqual(store.read()["PHONE_PROVIDER"], "twilio")
                self.assertEqual(store.read()["PHONE_TRANSFER_TARGET"], "+15551234567")
                await main.patch_config(main.EnvUpdate(phone_provider="none", phone_transfer_target="", twilio_auth_token=""))
                saved = store.read()
                self.assertEqual(saved["DEFAULT_REALTIME_PROVIDER"], "gemini")
                self.assertEqual(saved["OPENAI_API_KEY"], "keep")
                self.assertEqual(saved["TWILIO_AUTH_TOKEN"], "existing")
                self.assertEqual(saved["PHONE_TRANSFER_TARGET"], "")

    async def test_public_routes(self):
        path = "/phone/twilio/inbound"
        base = "https://phone.example"
        params = {"CallSid": "CA1", "From": "+1234"}
        signature = RequestValidator("secret").compute_signature(base + path, params)
        request = Request({"type": "http", "path": path, "method": "POST", "query_string": b"",
                           "headers": [(b"host", b"phone.example"), (b"x-twilio-signature", signature.encode())]})
        with patch.object(main, "env_store") as store, patch.object(main, "public_tunnel_manager") as tunnel:
            store.read.return_value = {"PHONE_PROVIDER": "twilio", "TWILIO_AUTH_TOKEN": "secret"}
            tunnel.status.return_value.public_base_url = base
            self.assertTrue(main.valid_twilio_signature(request, params))
            self.assertFalse(main.valid_twilio_signature(request, {**params, "CallSid": "CA2"}))
            for route in ["/phone/connect", "/phone/status", "/phone/twilio/debugger", "/config", "/phone/telnyx/webhook"]:
                res = await main.restrict_public_tunnel_surface(Request({**request.scope, "path": route}), AsyncMock())
                self.assertEqual(res.status_code, 404)

    async def test_media_signature(self):
        path = "/phone/twilio/media"
        signature = RequestValidator("secret").compute_signature("wss://phone.example" + path + "/", {})
        with patch.object(main, "env_store") as store, patch.object(main, "public_tunnel_manager") as tunnel:
            store.read.return_value = {"PHONE_PROVIDER": "twilio", "TWILIO_AUTH_TOKEN": "secret"}
            tunnel.status.return_value.public_base_url = "https://phone.example"
            for value, valid in [(signature, True), ("invalid", False), ("", False)]:
                ws = main.WebSocket({"type": "websocket", "path": path, "query_string": b"",
                                    "headers": [(b"host", b"phone.example"), (b"x-twilio-signature", value.encode())]},
                                   AsyncMock(), AsyncMock())
                self.assertEqual(main.valid_twilio_signature(ws, main.FormData()), valid)

    async def test_saved_call_limit(self):
        with tempfile.TemporaryDirectory() as root:
            db = Database(Path(root) / "test.db")
            with patch.object(main, "db", db), patch.object(main, "session_manager") as manager:
                await main.set_call_limit(main.CallLimit(minutes=30))
                self.assertEqual(manager.session_limit_seconds, 1800)
                self.assertEqual(db.get_setting("call_minutes"), "30")
                for minutes in (0, 61):
                    with self.assertRaises(ValueError):
                        main.CallLimit(minutes=minutes)

    async def test_tool_switch_after_restart(self):
        with tempfile.TemporaryDirectory() as root:
            db = Database(Path(root) / "test.db")
            with patch.object(main, "db", db), patch.object(main, "tool_registry", main.configured_registry(db)):
                for enabled in [False, True]:
                    await main.set_tool_enabled("transfer_call", main.ToolEnabledUpdate(enabled=enabled))
                    self.assertEqual(main.configured_registry(db).get("transfer_call").enabled, enabled)

    async def test_realtime_preview(self):
        ws = MagicMock()
        ws.send = AsyncMock()
        ws.__aiter__.return_value = [json.dumps({"type": "response.output_audio.delta", "delta": base64.b64encode(b"pcm!").decode()}),
                                     json.dumps({"type": "response.done", "response": {"status": "completed"}})]
        with patch("voice_agent.core.voice_preview.connect") as connect:
            connect.return_value.__aenter__.return_value = ws
            audio = await VoicePreviewService(main.env_store, {})._generate_openai_preview({"OPENAI_API_KEY": "test"}, "ash", "hello")
            self.assertTrue(audio.startswith(b"RIFF") and audio.endswith(b"pcm!"))
            self.assertEqual(json.loads(ws.send.await_args.args[0])["response"]["audio"]["output"]["voice"], "ash")
