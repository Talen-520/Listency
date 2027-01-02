"""Upgrade a populated, synthetic v0.5.1 installation without Git or network access."""

import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from voice_agent.analytics import build_local_analytics
from voice_agent.calendar import reservations
from voice_agent.config.env_store import DEFAULT_GEMINI_LIVE_MODEL, EnvStore
from voice_agent.storage.database import Database


FIXTURES = Path(__file__).parent / "fixtures"
REPORT_TIME = datetime(2026, 7, 30, 21, tzinfo=UTC)


class UpgradeFrom051Test(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))
        root = Path(tmp).resolve()
        self.enterContext(patch.dict(os.environ, VOICE_AGENT_ROOT=str(root)))
        self.path = root / "data" / "voice_agent.sqlite3"
        self.path.parent.mkdir()
        shutil.copyfile(FIXTURES / "v0_5_1.env.example", root / ".env")
        with closing(sqlite3.connect(self.path)) as conn:
            conn.executescript((FIXTURES / "v0_5_1.sql").read_text(encoding="utf-8"))

    def snapshot(self):
        # Compare all original fields, including IDs, links, timestamps and opaque JSON.
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            return {name: [dict(row) for row in conn.execute(f'SELECT * FROM "{name}" ORDER BY rowid')]
                    for name, in tables}

    def test_full_history_and_custom_settings_survive_two_launches(self):
        original = self.snapshot()
        self.assertNotIn("reservations", original)
        self.assertTrue(all(original.values()))
        db = Database()
        self.assertEqual(db.path, self.path)
        upgraded = self.snapshot()
        for table, rows in original.items():
            with self.subTest(table=table):
                fields = rows[0].keys()
                self.assertEqual([{k: row[k] for k in fields} for row in upgraded[table]], rows)
        self.assertEqual(upgraded["reservations"], [])
        self.assertEqual(db.get_active_agent()["id"], "night")
        self.assertEqual(db.get_business_profile()["name"], "Test Salon")
        self.assertEqual(db.get_business_info_sections()["services"], "Haircuts")
        self.assertEqual(db.get_business_hours()["timezone"], "America/New_York")
        self.assertEqual(db.get_calendar_availability()["slots"][0]["id"], "morning")
        self.assertEqual(db.get_phone_call_by_session("phone1")["provider_stream_id"], "MZdemo")
        self.assertEqual(db.get_agent_evaluation("eval1")["passed_count"], 1)
        db = Database()
        self.assertEqual(self.snapshot(), upgraded)
        with db.open_connection() as conn:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_existing_request_can_be_confirmed_then_cancelled_after_restart(self):
        db = Database()
        tasks = {task["id"]: task for task in db.list_follow_up_tasks()}
        self.assertEqual((tasks[1]["status"], tasks[2]["status"]), ("new", "in_progress"))
        self.assertFalse(tasks[1]["has_reservation"])
        self.assertFalse(tasks[1]["booking_cancelled"])
        self.assertTrue(tasks[3]["is_test"])
        report = build_local_analytics(db, now=REPORT_TIME)
        self.assertEqual((report["bookings"]["requests"], report["bookings"]["confirmed"]), (1, 0))
        duplicate = db.create_booking("Alex", "Monday at 10", idempotency_key="abc")
        self.assertTrue(duplicate["deduplicated"])
        self.assertEqual(duplicate["id"], 1)

        update = SimpleNamespace(start="2099-03-02T10:00Z", end="2099-03-02T11:00Z",
                                 sms=False, cancel=False, version="")
        result = reservations.manage(db, EnvStore(), 1, update)
        self.assertEqual(result["sms"], "off")
        db = Database()
        self.assertEqual(reservations.reservation(db, 1), result["booking"])
        self.assertEqual(build_local_analytics(db, now=REPORT_TIME)["bookings"]["confirmed"], 1)
        update.cancel = True
        update.version = result["booking"]["event_id"]
        reservations.manage(db, EnvStore(), 1, update)
        db.clear_log_data()
        tasks = {task["id"]: task for task in Database().list_follow_up_tasks()}
        self.assertTrue(tasks[1]["booking_cancelled"])
        self.assertFalse(tasks[1]["has_reservation"])
        self.assertTrue(tasks[3]["is_test"])

    def test_pruned_sessions_do_not_remove_or_confirm_orphaned_requests(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("DELETE FROM sessions")
            conn.execute("DELETE FROM phone_calls")
        tasks = Database().list_follow_up_tasks()
        self.assertCountEqual([task["id"] for task in tasks], [1, 2, 3])
        self.assertFalse(any(task["has_reservation"] for task in tasks))
        self.assertEqual(next(task for task in tasks if task["id"] == 1)["caller_phone"], "+15550100101")

    def test_failed_backfill_rolls_back_schema_then_can_retry(self):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("""CREATE TRIGGER block_backfill BEFORE UPDATE ON follow_up_tasks
                            BEGIN SELECT RAISE(ABORT, 'forced failure'); END""")
        before = self.snapshot()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "forced failure"):
            Database()
        with closing(sqlite3.connect(self.path)) as conn:
            self.assertIsNone(conn.execute("SELECT name FROM sqlite_master WHERE name='reservations'").fetchone())
            self.assertNotIn("is_test", [row[1] for row in conn.execute("PRAGMA table_info(follow_up_tasks)")])
            conn.execute("DROP TRIGGER block_backfill")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(sum(task["is_test"] for task in Database().list_follow_up_tasks()), 1)

    def test_settings_survive_first_launch_and_save(self):
        store = EnvStore()
        before = store.path.read_bytes()
        store.ensure_files()
        config = store.read()
        public = store.read_public()
        self.assertEqual(store.path.read_bytes(), before)
        self.assertEqual(config["GEMINI_LIVE_MODEL"], DEFAULT_GEMINI_LIVE_MODEL)
        for key, value in {
            "OPENAI_API_KEY": "demo-openai-001",
            "GEMINI_API_KEY": "demo-gemini-002",
            "TWILIO_AUTH_TOKEN": "demo-twilio-003",
            "TWILIO_ACCOUNT_SID": "ACdemo-account",
            "TWILIO_PHONE_NUMBER_SID": "PNdemo-number",
        }.items():
            self.assertEqual(config[key], value)
            self.assertNotIn(value, str(public))
        store.write({"OPENAI_DEFAULT_VOICE": "cedar"})
        self.assertEqual(EnvStore().read(), {**config, "OPENAI_DEFAULT_VOICE": "cedar"})
        self.assertEqual(config["TWILIO_PHONE_NUMBER"], "+15550100202")
        self.assertEqual(config["PHONE_PROVIDER"], "twilio")
        self.assertEqual(config["PHONE_LAST_PROVISIONED_URL"], "https://phone.example")
        self.assertEqual(config["DEFAULT_REALTIME_PROVIDER"], "gemini")
        self.assertEqual(config["OPENAI_DEFAULT_VOICE"], "marin")
        self.assertEqual(config["GEMINI_DEFAULT_VOICE"], "Zephyr")
        self.assertEqual(config["CLOUDFLARED_BIN"], "/Example Folder/cloudflared")
