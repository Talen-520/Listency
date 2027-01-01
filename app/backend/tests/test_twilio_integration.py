"""Drive signed Twilio requests through FastAPI without a listener or live accounts."""

import asyncio
import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit
from xml.etree import ElementTree

from twilio.request_validator import RequestValidator

from voice_agent import main
from voice_agent.config.env_store import EnvStore
from voice_agent.core.session_manager import SessionManager
from voice_agent.phone.manager import PhoneManager
from voice_agent.providers.base import ProviderSessionHandle
from voice_agent.storage.database import Database
from voice_agent.tunnel import PublicTunnelManager


BASE = "https://phone.example"
TOKEN = "test-token"
CALL = {"CallSid": "CA123", "From": "+15550100101", "To": "+15550100202", "Direction": "inbound"}


def tool(name, call_id, **args):
    return {"type": "provider.tool_call.done", "tool_name": name,
            "tool_call_id": call_id, "arguments": json.dumps(args)}


class ScriptedRealtime:
    """Emit the scripted turn only after the caller's first audio reaches the provider."""

    display_name = "Test realtime"

    def __init__(self):
        self.events = []
        self.audio = []
        self.results = []
        self.closed = []

    async def start_session(self, session_id, env, session_config, event_callback):
        self.config = session_config
        self.emit = event_callback
        return ProviderSessionHandle(env["PHONE_REALTIME_PROVIDER"], session_id, {})

    async def send_audio(self, handle, pcm16_chunk):
        self.audio.append(pcm16_chunk)
        for event in self.events:
            await self.emit(event)

    async def send_tool_result(self, handle, tool_call_id, output):
        self.results.append((tool_call_id, output))

    async def close_session(self, handle):
        self.closed.append(handle.provider_session_id)


class TwilioIntegrationTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.db = Database(root / "calls.sqlite3")
        self.env = EnvStore(root / ".env", root / ".env.example")
        self.env.write({
            "PHONE_PROVIDER": "twilio", "TWILIO_AUTH_TOKEN": TOKEN, "TWILIO_ACCOUNT_SID": "ACtest",
            "TWILIO_PHONE_NUMBER": CALL["To"], "PHONE_REALTIME_PROVIDER": "openai",
            "PHONE_CONNECTION_MODE": "manual", "PHONE_PUBLIC_BASE_URL": BASE,
        })
        self.ai = ScriptedRealtime()
        self.sessions = SessionManager(self.db, self.env, {"openai": self.ai, "gemini": self.ai},
                                       main.enabled_tools_for_provider)
        tunnel = PublicTunnelManager()
        phones = PhoneManager(self.db, self.env, self.sessions, tunnel)
        self.enterContext(patch.multiple(
            main, db=self.db, env_store=self.env, session_manager=self.sessions, phone_manager=phones,
            tool_registry=main.configured_registry(self.db), public_tunnel_manager=tunnel,
        ))
        self.twilio = self.enterContext(patch.object(phones.providers["twilio"], "_request"))
        self.addAsyncCleanup(self.sessions.stop_background)

    @staticmethod
    def scope(url, form=None, token=TOKEN):
        parts = urlsplit(url)
        ws = parts.scheme == "wss"
        signature = RequestValidator(token).compute_signature(url, form or {})
        return {
            "type": "websocket" if ws else "http", "scheme": parts.scheme,
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "method": "GET" if ws else "POST", "path": parts.path, "query_string": b"",
            "headers": [(b"host", parts.netloc.encode()), (b"x-twilio-signature", signature.encode()),
                        (b"content-type", b"application/x-www-form-urlencoded")],
        }

    async def post(self, route, form, *, token=TOKEN, expected=200):
        messages = asyncio.Queue()
        messages.put_nowait({"type": "http.request", "body": urlencode(form).encode()})
        response = []

        async def collect(message):
            response.append(message)

        scope = self.scope(BASE + "/phone/twilio/" + route, form, token)
        await asyncio.wait_for(main.app(scope, messages.get, collect), 5)
        self.assertEqual(response[0]["status"], expected)
        return b"".join(message["body"] for message in response[1:])

    async def stream(self, *events, caller_stops=False, start_fails=False):
        twiml = ElementTree.fromstring(await self.post("inbound", CALL))
        stream = twiml.find("./Connect/Stream")
        self.assertIsNotNone(stream)
        url = stream.attrib["url"]
        self.assertEqual(url, "wss://phone.example/phone/twilio/media")
        params = {p.attrib["name"]: p.attrib["value"] for p in stream.findall("Parameter")}
        self.assertEqual(params, {"callSid": CALL["CallSid"], "from": CALL["From"], "to": CALL["To"]})

        incoming = asyncio.Queue()
        incoming.put_nowait({"type": "websocket.connect"})

        def send_frame(event, **data):
            incoming.put_nowait({"type": "websocket.receive", "text": json.dumps({"event": event, **data})})

        send_frame("connected")
        send_frame("start", start={"streamSid": "MZ123", "callSid": params["callSid"], "customParameters": params})
        if not start_fails:
            send_frame("media", media={"payload": base64.b64encode(b"\xfe" * 160).decode()})
        self.ai.events = events
        outgoing = []

        async def receive_reply(message):
            if message["type"] == "websocket.send":
                outgoing.append(json.loads(message["text"]))
                # Wait for the reply before sending stop, just as a caller would.
                if caller_stops:
                    send_frame("stop")

        await asyncio.wait_for(main.app(self.scope(url), incoming.get, receive_reply), 5)
        self.assertFalse(self.sessions.active_sessions)
        call, = self.db.list_phone_calls()
        self.assertEqual(call["provider_call_id"], CALL["CallSid"])
        self.assertEqual(call["from_number"], CALL["From"])
        self.assertEqual(call["to_number"], CALL["To"])
        if start_fails:
            self.assertIsNone(call["session_id"])
            self.assertFalse(self.db.list_sessions())
            return call, outgoing
        # A transfer outlives the AI session until Twilio posts the dial result.
        if call["status"] == "transferring":
            self.assertIsNone(call["ended_at"])
        else:
            self.assertIsNotNone(call["ended_at"])
        session, = self.db.list_sessions()
        self.assertEqual(call["session_id"], session["id"])
        self.assertEqual(call["provider_stream_id"], "MZ123")
        self.assertEqual(session["mode"], "phone_call")
        self.assertEqual(self.ai.closed, [session["id"]])
        self.assertIsNotNone(session["ended_at"])
        return call, outgoing

    @staticmethod
    def reply():
        return {"type": "provider.output_audio.delta", "sample_rate": 24000,
                "audio": base64.b64encode(b"\x08\x00" * 480).decode()}

    async def test_booking_replayed_tool_and_agent_goodbye(self):
        booking = tool("create_booking", "book", customer_name="Sam", phone_number=CALL["From"],
                       booking_time="Friday at noon", idempotency_key="request-1")
        call, audio = await self.stream(
            {"type": "provider.transcript.done", "is_final": True, "speaker": "user", "content": "Friday at noon"},
            booking, booking, tool("end_call", "end", reason="done"),
            {"type": "provider.transcript.done", "is_final": True, "speaker": "assistant", "content": "Goodbye"},
            self.reply(), {"raw_type": "response.output_audio.done"},
        )
        self.assertEqual(self.ai.audio, [b"\x08\x00" * 480])
        self.assertEqual(audio, [{"event": "media", "streamSid": "MZ123",
                                  "media": {"payload": base64.b64encode(b"\xfe" * 160).decode()}}])
        self.assertIn(CALL["From"], self.ai.config["instructions"])
        self.assertIn("create_booking", [t["name"] for t in self.ai.config["tools"]])
        self.assertEqual([key for key, _ in self.ai.results], ["book", "end"])
        result = self.ai.results[0][1]["result"]
        self.assertEqual(result["confirmation_status"], "request_captured_not_confirmed")
        task, = self.db.list_follow_up_tasks()
        self.assertEqual(task["id"], result["follow_up_task"]["id"])
        self.assertEqual(task["session_id"], call["session_id"])
        self.assertEqual(task["type"], "booking_request")
        self.assertFalse(task["has_reservation"])
        self.assertFalse(task["is_test"])
        tools = self.db.list_tool_calls(session_id=call["session_id"])
        self.assertCountEqual([(t["tool_name"], t["status"]) for t in tools],
                              [("create_booking", "completed"), ("end_call", "completed")])
        transcripts = self.db.list_transcripts(call["session_id"])
        self.assertCountEqual([(t["speaker"], t["content"]) for t in transcripts if t["speaker"] != "system"],
                              [("user", "Friday at noon"), ("assistant", "Goodbye")])
        self.assertEqual((call["status"], call["ended_reason"]), ("completed", "agent_hung_up"))
        self.assertEqual(self.db.list_sessions()[0]["ended_reason"], "agent_hung_up")

    async def test_gemini_callback_then_caller_stops(self):
        self.env.write({"PHONE_REALTIME_PROVIDER": "gemini"})
        call, _ = await self.stream(tool("log_customer_request", "cb", request_type="callback",
                                         request="Please call back"), self.reply(), caller_stops=True)
        self.assertEqual(self.ai.audio, [b"\x08\x00" * 320])
        self.assertEqual(self.db.list_sessions()[0]["provider"], "gemini")
        self.assertEqual(call["ended_reason"], "caller_hung_up")
        self.assertEqual(self.db.list_sessions()[0]["ended_reason"], "caller_hung_up")
        await self.post("status", {**CALL, "CallStatus": "completed"})
        task, = self.db.list_follow_up_tasks()
        self.assertEqual((task["type"], task["session_id"]), ("callback", call["session_id"]))
        self.assertEqual(task["summary"], "Please call back")

    async def transfer(self):
        target = "+15550100303"
        self.env.write({"PHONE_TRANSFER_TARGET": target})
        call, _ = await self.stream(tool("transfer_call", "transfer", target="staff"),
                                    self.reply(), caller_stops=True)
        self.assertEqual(call["status"], "transferring")
        self.twilio.assert_called_once()
        _, method, path, data = self.twilio.call_args.args
        self.assertEqual(method, "POST")
        self.assertTrue(path.endswith("/Calls/CA123.json"))
        dial = ElementTree.fromstring(data["Twiml"]).find("Dial")
        self.assertEqual(dial.text, target)
        self.assertEqual(dial.attrib["action"], BASE + "/phone/twilio/dial-result")
        self.assertNotIn(target, json.dumps(self.ai.results))
        self.assertEqual(self.ai.results[0][1]["result"]["status"], "transferring")
        return call

    async def test_successful_transfer_finishes_without_follow_up(self):
        await self.transfer()
        await self.post("dial-result", {**CALL, "DialCallStatus": "completed"})
        await self.post("status", {**CALL, "CallStatus": "completed"})
        call, = self.db.list_phone_calls()
        self.assertEqual((call["status"], call["ended_reason"]), ("transferred", "transferred"))
        self.assertIsNotNone(call["ended_at"])
        self.assertFalse(self.db.list_follow_up_tasks())

    async def test_unanswered_transfer_and_retried_dial_result(self):
        call = await self.transfer()
        for _ in range(2):
            await self.post("dial-result", {**CALL, "DialCallStatus": "no-answer"})
        task, = self.db.list_follow_up_tasks()
        self.assertEqual((task["type"], task["phone_call_id"]), ("callback", call["id"]))
        self.assertEqual(task["caller_phone"], CALL["From"])
        final, = self.db.list_phone_calls()
        self.assertEqual((final["status"], final["ended_reason"]), ("failed", "transfer_failed"))
        self.assertIsNotNone(final["ended_at"])

    async def test_missed_call_before_media_creates_one_callback_on_repeated_status(self):
        await self.post("inbound", CALL)
        for _ in range(2):
            await self.post("status", {**CALL, "CallStatus": "no-answer"})
        self.assertFalse(self.db.list_sessions())
        call, = self.db.list_phone_calls()
        task, = self.db.list_follow_up_tasks()
        self.assertEqual((call["provider_call_id"], call["ended_reason"]), (CALL["CallSid"], "no-answer"))
        self.assertEqual((task["source_event"], task["phone_call_id"]), ("missed_call", call["id"]))
        self.assertEqual(task["caller_phone"], CALL["From"])

    async def test_provider_start_failure_leaves_a_single_actionable_task(self):
        with patch.object(self.ai, "start_session", side_effect=RuntimeError("provider unavailable")) as start:
            call, audio = await self.stream(start_fails=True)
            start.assert_awaited_once()
        await self.post("status", {**CALL, "CallStatus": "failed"})
        self.assertFalse(audio)
        self.assertEqual((call["status"], call["ended_reason"]), ("failed", "provider_error"))
        self.assertIsNotNone(call["ended_at"])
        task, = self.db.list_follow_up_tasks()
        self.assertEqual((task["type"], task["source_event"]), ("provider_failure", "phone_session_start_failed"))
        self.assertEqual((task["phone_call_id"], task["caller_phone"]), (call["id"], CALL["From"]))
        self.assertEqual(task["priority"], "high")

    async def test_provider_failure_does_not_duplicate_missed_call_task(self):
        call, _ = await self.stream({"type": "provider.error", "message": "provider unavailable"})
        await self.post("status", {**CALL, "CallStatus": "failed"})
        self.assertEqual((call["status"], call["ended_reason"]), ("failed", "provider_error"))
        self.assertEqual(self.db.list_sessions()[0]["status"], "error")
        task, = self.db.list_follow_up_tasks()
        self.assertEqual((task["type"], task["phone_call_id"]), ("provider_failure", call["id"]))
        self.assertEqual(task["session_id"], call["session_id"])

    async def test_invalid_signatures_cannot_start_calls_or_create_tasks(self):
        await self.post("inbound", CALL, token="invalid", expected=403)
        await self.post("status", {**CALL, "CallStatus": "busy"}, token="invalid", expected=403)
        frames = asyncio.Queue()
        frames.put_nowait({"type": "websocket.connect"})
        response = asyncio.Queue()
        scope = self.scope("wss://phone.example/phone/twilio/media", token="invalid")
        await asyncio.wait_for(main.app(scope, frames.get, response.put), 5)
        close = response.get_nowait()
        self.assertEqual((close["type"], close["code"]), ("websocket.close", 1008))
        self.assertFalse(self.db.list_sessions())
        self.assertFalse(self.db.list_phone_calls())
        self.assertFalse(self.db.list_follow_up_tasks())
