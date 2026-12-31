from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from voice_agent.analytics import build_local_analytics
from voice_agent.config.env_store import EnvStore
from voice_agent.phone.base import PhoneConfigError, PhoneProvisionResult
from voice_agent.phone.manager import PhoneManager
from voice_agent.phone.staff import resolve_number
from voice_agent.phone.twilio import TwilioPhoneAdapter
from voice_agent.storage.database import Database
from voice_agent.tunnel import TunnelStatus


class FakeTunnelManager:
    def __init__(self, status: TunnelStatus) -> None:
        self._status = status

    def status(self, env: dict[str, str]) -> TunnelStatus:
        return self._status

    async def ready(self) -> bool:
        return self._status.status == "running"

    async def start(self, env: dict[str, str]) -> TunnelStatus:
        return self._status

    async def stop(self) -> TunnelStatus:
        self._status = TunnelStatus(mode="automatic", status="stopped")
        return self._status


class FakePhoneProvider:
    def __init__(self) -> None:
        self.provision_count = 0

    def validate_config(self, env: dict[str, str]) -> None:
        return None

    async def provision(self, env: dict[str, str], tunnel: TunnelStatus) -> PhoneProvisionResult:
        self.provision_count += 1
        return PhoneProvisionResult(
            provider="twilio",
            status="configured",
            message="configured",
            public_base_url=tunnel.public_base_url,
            inbound_url=f"{tunnel.public_base_url}/phone/twilio/inbound",
            media_url=f"{tunnel.public_ws_url}/phone/twilio/media",
        )


class FailingPhoneProvider(FakePhoneProvider):
    async def provision(self, env: dict[str, str], tunnel: TunnelStatus) -> PhoneProvisionResult:
        self.provision_count += 1
        raise PhoneConfigError("Twilio API request failed: unauthorized")


def create_manager(root: Path, tunnel: TunnelStatus) -> tuple[PhoneManager, EnvStore, FakePhoneProvider]:
    db = Database(root / "test.sqlite3")
    env = EnvStore(root / ".env", root / ".env.example")
    env.write(
        {
            "PHONE_PROVIDER": "twilio",
            "TWILIO_ACCOUNT_SID": "AC123",
            "TWILIO_AUTH_TOKEN": "token",
            "TWILIO_PHONE_NUMBER": "+15551234567",
            "PHONE_LAST_PROVISIONED_URL": "https://old.trycloudflare.com",
        }
    )
    manager = PhoneManager(db, env, session_manager=None, tunnel_manager=FakeTunnelManager(tunnel))  # type: ignore[arg-type]
    provider = FakePhoneProvider()
    manager.providers = {"twilio": provider}  # type: ignore[dict-item]
    return manager, env, provider


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.manager, self.env, self.provider = create_manager(Path(tmp.name), self.running("initial"))
        self.tunnel = self.manager.tunnel_manager
        self.addAsyncCleanup(self.manager.stop_connection)

    @staticmethod
    def running(name):
        return TunnelStatus("automatic", "running", f"https://{name}.example", f"wss://{name}.example")

    async def test_watchdog_updates_both_twilio_callbacks_and_stops(self):
        self.env.write({"TWILIO_PHONE_NUMBER_SID": "PNtest"})
        adapter = TwilioPhoneAdapter()
        self.manager.providers["twilio"] = adapter
        ticks = asyncio.Queue()
        resume = asyncio.Event()

        async def sleep(delay):
            ticks.put_nowait(delay)
            await resume.wait()
            resume.clear()

        with patch.object(adapter, "_request") as request, patch("voice_agent.phone.manager.asyncio.sleep", sleep):
            await self.manager.connect()
            self.assertEqual(await asyncio.wait_for(ticks.get(), 1), 5)
            self.tunnel._status = self.running("rotated")
            resume.set()
            self.assertEqual(await asyncio.wait_for(ticks.get(), 1), 5)
            await self.manager.stop_connection()
            self.assertEqual(request.call_count, 2)
            _, method, path, fields = request.call_args.args
            self.assertEqual(method, "POST")
            self.assertTrue(path.endswith("/IncomingPhoneNumbers/PNtest.json"))
            self.assertEqual(fields["VoiceUrl"], "https://rotated.example/phone/twilio/inbound")
            self.assertEqual(fields["StatusCallback"], "https://rotated.example/phone/twilio/status")
            self.assertFalse(self.manager.status()["recovery"]["enabled"])

    async def test_exited_tunnel_restarts_and_url_changes_are_provisioned_once(self):
        await self.manager.connect()
        self.tunnel._status = TunnelStatus("automatic", "stopped")

        async def restart(env):
            self.tunnel._status = self.running("restarted")
            return self.tunnel._status

        self.tunnel.start = AsyncMock(side_effect=restart)
        await asyncio.gather(self.manager._monitor_tick(), self.manager._monitor_tick())
        self.tunnel.start.assert_awaited_once()
        self.assertEqual(self.provider.provision_count, 2)
        self.assertEqual(self.env.read()["PHONE_LAST_PROVISIONED_URL"], "https://restarted.example")
        self.tunnel._status = self.running("changed")
        await self.manager._monitor_tick()
        self.assertEqual(self.provider.provision_count, 3)
        self.assertTrue(self.manager.status()["configured"])

    async def test_transient_outage_recovers_without_webhook_writes_or_interrupting_calls(self):
        await self.manager.connect()
        self.tunnel.ready = AsyncMock(side_effect=[False, False, False, True])
        self.manager.session_manager = SimpleNamespace(active_sessions={"id": SimpleNamespace(phone_provider="twilio")})
        for _ in range(3):
            await self.manager._monitor_tick()
            self.assertFalse(self.manager.status()["configured"])
        self.assertEqual(self.manager.status()["recovery"]["state"], "failed")
        await self.manager._monitor_tick()
        self.assertTrue(self.manager.status()["configured"])
        self.assertEqual(self.provider.provision_count, 1)

    async def test_network_returns_after_restart_failures(self):
        await self.manager.connect()
        self.tunnel.ready = AsyncMock(return_value=False)
        for delay in (5, 10, 20, 40, 60, 60):
            await self.manager._monitor_tick()
            self.assertEqual(self.manager.status()["recovery"]["delay_seconds"], delay)
        self.assertEqual(self.tunnel._status.status, "stopped")
        events = [log["event"] for log in self.manager.db.list_logs()]
        self.assertEqual(events.count("phone_recovery_failed"), 1)
        self.tunnel.ready.return_value = True
        self.tunnel._status = self.running("new")
        await self.manager._monitor_tick()
        self.assertTrue(self.manager.status()["configured"])
        self.assertEqual(self.manager.status()["recovery"]["failures"], 0)
        self.assertEqual(self.manager.db.list_logs()[0]["event"], "phone_recovered")

    async def test_webhook_failure_retries_without_restarting_healthy_tunnel(self):
        await self.manager.connect()
        self.tunnel._status = self.running("new")
        self.manager.providers["twilio"] = FailingPhoneProvider()
        for _ in range(4):
            await self.manager._monitor_tick()
        self.assertEqual(self.manager.status()["recovery"]["stage"], "webhook")
        self.assertFalse(self.manager.status()["configured"])
        self.assertEqual(self.env.read()["PHONE_LAST_PROVISIONED_URL"], "https://initial.example")
        self.manager.providers["twilio"] = self.provider
        await self.manager._monitor_tick()
        self.assertTrue(self.manager.status()["configured"])
        self.assertEqual(self.provider.provision_count, 2)

    async def test_failed_connect_still_repairs_webhook_after_network_flap_at_same_url(self):
        self.env.write({"PHONE_LAST_PROVISIONED_URL": "https://initial.example"})
        self.manager.providers["twilio"] = FailingPhoneProvider()
        with self.assertRaises(PhoneConfigError):
            await self.manager.connect()
        self.assertTrue(self.manager.status()["recovery"]["enabled"])
        self.manager.providers["twilio"] = self.provider
        self.tunnel.ready = AsyncMock(side_effect=[False, True, True])
        for _ in range(3):
            await self.manager._monitor_tick()
        self.assertEqual(self.provider.provision_count, 1)
        self.assertTrue(self.manager.status()["configured"])

    async def test_stop_during_restart_prevents_reprovision_and_future_retries(self):
        await self.manager.connect()
        self.tunnel._status = TunnelStatus("automatic", "stopped")
        started, resume = asyncio.Event(), asyncio.Event()

        async def delayed(env):
            started.set()
            await resume.wait()
            return self.running("late")

        self.tunnel.start = delayed
        tick = asyncio.create_task(self.manager._monitor_tick())
        await asyncio.wait_for(started.wait(), 1)
        stop = asyncio.create_task(self.manager.stop_connection())
        await asyncio.sleep(0)
        resume.set()
        await asyncio.gather(stop, tick)
        await self.manager._monitor_tick()
        self.assertFalse(self.manager.status()["recovery"]["enabled"])
        self.assertEqual(self.provider.provision_count, 1)

    async def test_manual_connection_has_no_watchdog(self):
        self.env.write({"PHONE_CONNECTION_MODE": "manual"})
        await self.manager.connect()
        self.assertFalse(self.manager.status()["recovery"]["enabled"])


class PhoneManagerTest(unittest.IsolatedAsyncioTestCase):
    def test_missed_inbound_calls_create_one_callback_per_sid(self):
        with tempfile.TemporaryDirectory() as root:
            manager, _, _ = create_manager(Path(root), TunnelStatus(mode="automatic", status="running"))
            db = manager.db
            form = {"Direction": "inbound", "From": "+15555551234", "To": "+15551234567"}
            for status in ("busy", "no-answer", "failed", "canceled"):
                for _ in range(2):
                    manager.record_twilio_status({**form, "CallSid": status, "CallStatus": status})
            self.assertEqual(len(db.list_phone_calls()), 4)
            highlights = build_local_analytics(db)["highlights"]
            self.assertEqual(highlights["callbacks"], 4)
            self.assertEqual(highlights["provider_failures"], 1)
            tasks = db.list_follow_up_tasks()
            self.assertEqual(len(tasks), 4)
            for task in tasks:
                self.assertEqual(task["type"], "callback")
                self.assertEqual(task["source_event"], "missed_call")
                self.assertEqual(task["caller_phone"], form["From"])
                self.assertIn(task["phone_call_id"], {row["id"] for row in db.list_phone_calls()})

    def test_missed_call_ignores_other_legs_and_existing_sessions(self):
        with tempfile.TemporaryDirectory() as root:
            manager, _, _ = create_manager(Path(root), TunnelStatus(mode="automatic", status="running"))
            db = manager.db
            db.attach_phone_session(db.create_phone_call("twilio", "answered"), "session")
            form = {"CallSid": "CA1", "Direction": "inbound", "CallStatus": "no-answer"}
            for overrides in ({"CallSid": ""}, {"CallSid": "answered"}, {"Direction": "outbound-dial"},
                              {"ParentCallSid": "parent"}, {"CallStatus": "ringing"}, {"CallStatus": "completed"}):
                manager.record_twilio_status({**form, **overrides})
            self.assertEqual(len(db.list_phone_calls()), 1)
            self.assertEqual(db.list_follow_up_tasks(), [])

    def test_overnight_department_and_untrusted_target(self):
        with tempfile.TemporaryDirectory() as root:
            db = Database(Path(root) / "db")
            db.set_setting("business_hours", json.dumps({"timezone": "UTC"}))
            db.set_setting("staff", json.dumps([
                dict(name="Alex", department="Salon", start="22:00", end="06:00", phone="+15551234500")]))
            night = datetime(2028, 1, 1, 1, tzinfo=UTC)
            self.assertEqual(resolve_number(db, "salon", "", night), "+15551234500")
            with self.assertRaises(PhoneConfigError):
                resolve_number(db, "Alex", "", night.replace(hour=6))
            with self.assertRaises(PhoneConfigError):
                resolve_number(db, "+15555555555", "", night)

    async def test_directory_and_unanswered_dial(self):
        from unittest.mock import AsyncMock
        with tempfile.TemporaryDirectory() as root:
            manager, env, provider = create_manager(Path(root), TunnelStatus(
                mode="automatic", status="running", public_base_url="https://phone.example"))
            manager.db.set_setting("staff", json.dumps([
                dict(name="Alex", department="Salon", start="00:00", end="00:00", phone="+15551234500")]))
            provider.transfer_call = AsyncMock(return_value={"status": "transferring", "target": "+15551234500"})
            pk = manager.db.create_phone_call("twilio", "CA1", "+15555551234", "+15555551235")
            manager.db.attach_phone_session(pk, "s")
            result = await manager.transfer_for_session("s", "alex")
            self.assertNotIn("target", result)
            self.assertEqual(provider.transfer_call.await_args.args[2], "+15551234500")
            await manager.finish_phone_call(pk, status="completed")
            for _ in range(2):
                manager.record_dial_result("CA1", "no-answer")
            self.assertEqual([t["caller_phone"] for t in manager.db.list_follow_up_tasks()], ["+15555551234"])
            self.assertEqual(manager.db.get_phone_call_by_session("s")["ended_reason"], "transfer_failed")

    async def test_status_marks_reprovision_required_when_tunnel_url_changes(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            manager, _env, _provider = create_manager(
                Path(tmp),
                TunnelStatus(
                    mode="automatic",
                    status="running",
                    public_base_url="https://new.trycloudflare.com",
                    public_ws_url="wss://new.trycloudflare.com",
                ),
            )

            status = manager.status()

            self.assertFalse(status["configured"])
            self.assertTrue(status["reprovision_required"])
            self.assertIn("Tunnel URL changed", status["reprovision_reason"])

    async def test_connect_reprovisions_changed_tunnel_url(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            manager, env, provider = create_manager(
                Path(tmp),
                TunnelStatus(
                    mode="automatic",
                    status="running",
                    public_base_url="https://new.trycloudflare.com",
                    public_ws_url="wss://new.trycloudflare.com",
                ),
            )

            result = await manager.connect()

            self.assertEqual(provider.provision_count, 1)
            self.assertTrue(result["phone"]["configured"])
            self.assertFalse(result["phone"]["reprovision_required"])
            self.assertEqual(env.read()["PHONE_LAST_PROVISIONED_URL"], "https://new.trycloudflare.com")

    async def test_connect_failure_logs_error_without_updating_last_provisioned_url(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            manager, env, _provider = create_manager(
                Path(tmp),
                TunnelStatus(
                    mode="automatic",
                    status="running",
                    public_base_url="https://new.trycloudflare.com",
                    public_ws_url="wss://new.trycloudflare.com",
                ),
            )
            failing_provider = FailingPhoneProvider()
            manager.providers = {"twilio": failing_provider}  # type: ignore[dict-item]

            with self.assertRaises(PhoneConfigError):
                await manager.connect()

            logs = manager.db.list_logs(limit=5)
            self.assertEqual(failing_provider.provision_count, 1)
            self.assertEqual(env.read()["PHONE_LAST_PROVISIONED_URL"], "https://old.trycloudflare.com")
            self.assertTrue(manager.status()["reprovision_required"])
            self.assertEqual(logs[0]["event"], "phone_provision_failed")
            self.assertEqual(logs[0]["level"], "error")
            self.assertIn("Twilio API request failed", logs[0]["message"])
            metadata = json.loads(logs[0]["metadata_json"])
            self.assertEqual(metadata["public_base_url"], "https://new.trycloudflare.com")

    async def test_transfer_failure_creates_follow_up_task(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            manager, _env, _provider = create_manager(
                Path(tmp),
                TunnelStatus(
                    mode="automatic",
                    status="running",
                    public_base_url="https://new.trycloudflare.com",
                    public_ws_url="wss://new.trycloudflare.com",
                ),
            )
            phone_call_id = manager.db.create_phone_call("twilio", "CA123", "+15550001111", "+15552223333")
            manager.db.attach_phone_session(phone_call_id, "session-1")

            with self.assertRaises(PhoneConfigError):
                await manager.transfer_for_session("session-1", "front desk", "caller asked for staff")

            tasks = manager.db.list_follow_up_tasks()
            self.assertEqual(tasks[0]["type"], "transfer_failed")
            self.assertEqual(tasks[0]["priority"], "high")
            self.assertEqual(tasks[0]["caller_phone"], "+15550001111")
            self.assertIn("What happened: Transfer to front desk failed", tasks[0]["summary"])
            self.assertIn("Suggested next steps:", tasks[0]["summary"])
            self.assertIn("Check the transfer target phone number", tasks[0]["summary"])

    async def test_status_summarizes_recent_phone_call_outcomes(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            manager, _env, _provider = create_manager(
                Path(tmp),
                TunnelStatus(
                    mode="automatic",
                    status="running",
                    public_base_url="https://old.trycloudflare.com",
                    public_ws_url="wss://old.trycloudflare.com",
                ),
            )
            agent_call = manager.db.create_phone_call("twilio", "CA-agent", "+15550000001", "+15552223333")
            caller_call = manager.db.create_phone_call("twilio", "CA-caller", "+15550000002", "+15552223333")
            provider_call = manager.db.create_phone_call("twilio", "CA-provider", "+15550000003", "+15552223333")
            timeout_call = manager.db.create_phone_call("twilio", "CA-timeout", "+15550000004", "+15552223333")

            manager.db.update_phone_call_status(agent_call, "completed", ended_reason="agent_hung_up")
            manager.db.update_phone_call_status(caller_call, "caller_hung_up", ended_reason="caller_hung_up")
            manager.db.update_phone_call_status(provider_call, "failed", ended_reason="provider_error", error_message="quota")
            manager.db.update_phone_call_status(timeout_call, "completed", ended_reason="timeout_5_minutes")

            status = manager.status()
            outcomes = status["recent_call_summary"]["outcomes"]

            self.assertEqual(status["recent_call_summary"]["window_hours"], 24)
            self.assertEqual(status["recent_call_summary"]["total"], 4)
            self.assertEqual(outcomes["agent_hung_up"], 1)
            self.assertEqual(outcomes["caller_hung_up"], 1)
            self.assertEqual(outcomes["provider_error"], 1)
            self.assertEqual(outcomes["timeout_5_minutes"], 1)
            self.assertIn(status["last_call_outcome"], {"agent_hung_up", "caller_hung_up", "provider_error", "timeout_5_minutes"})


if __name__ == "__main__":
    unittest.main()
