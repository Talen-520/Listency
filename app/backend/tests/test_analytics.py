from __future__ import annotations

import asyncio
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

import voice_agent.main as main
from voice_agent.analytics import build_daily_calls, build_local_analytics
from voice_agent.storage.database import Database


class LocalAnalyticsTest(unittest.TestCase):
    def test_business_day_and_repeated_hour(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "db")
            db.set_business_hours({"timezone": "America/New_York"})
            now = datetime(2026, 11, 1, 19, tzinfo=UTC)
            self.assertEqual(build_daily_calls(db, now=now)["total"], 0)
            # Midnight in New York is 04:00 UTC. 01:00 occurs twice on this date.
            for hour in [3, 4, 5, 6, 22]:
                pk = db.create_phone_call("twilio", str(hour))
                if hour in (3, 5, 6):
                    db.attach_phone_session(pk, f"session-{hour}")
                with db.open_connection() as conn:
                    conn.execute("UPDATE phone_calls SET started_at=? WHERE id=?", (now.replace(hour=hour).isoformat(), pk))
            db.create_session("microphone", "openai", "test_call", "completed", now.isoformat())
            calls = build_daily_calls(db, now=now)
            self.assertEqual(calls["total"], 3)
            self.assertEqual(calls["answered"], 2)
            self.assertEqual(calls["hourly"], [1, 2] + [0] * 22)
            self.assertEqual(calls["timezone"], "America/New_York")
            report = build_local_analytics(db, now=now)
            self.assertEqual(report["hourly"][1], 2)
            self.assertEqual(report["trend"][10:12], [1, 1])
            self.assertEqual(report["timezone"], "America/New_York")

    def test_rolling_comparison_windows_and_empty_buckets(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "db")
            now = datetime(2026, 7, 1, 12, 25, tzinfo=UTC)
            for hours in (0, 1, 24, 25, 48, 49, 168, 336, 720, 1440, 1441, -1):
                call = db.create_phone_call("twilio", str(hours))
                with db.open_connection() as conn:
                    conn.execute("UPDATE phone_calls SET started_at=? WHERE id=?",
                                 ((now - timedelta(hours=hours)).isoformat(), call))
            for window, length, total, previous in [("24h", 24, 3, 2), ("7d", 7, 7, 1), ("30d", 30, 9, 1)]:
                report = build_local_analytics(db, window, now=now)
                self.assertEqual(len(report["trend"]), length)
                self.assertEqual(sum(report["trend"]), total)
                self.assertEqual(sum(report["hourly"]), total)
                self.assertEqual(report["calls"]["total"], total)
                self.assertEqual(report["previous"]["calls"]["total"], previous)
                self.assertEqual(sum(report["previous"]["trend"]), previous)
                self.assertEqual(report["previous"]["generated_at"], report["since"])
                self.assertIsNone(report["bookings"]["conversion_rate"])
            self.assertEqual(build_local_analytics(db, now=now)["trend"], [1] + [0] * 22 + [2])

    def test_booking_conversion_uses_request_cohort_and_current_reservation(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "db")
            now = datetime(2026, 7, 1, 12, tzinfo=UTC)
            db.create_session("mic", "openai", "test_call", "completed", "")
            db.add_tool_call("create_booking", {}, {}, "completed", "mic")
            with db.open_connection() as conn:
                conn.execute("UPDATE tool_calls SET started_at = ?", (now.isoformat(),))
            for label in ("confirmed", "cancelled", "pending", "manual_booking", "mic", "older", "future"):
                task = db.create_follow_up_task(type="booking_request", title=label, summary="",
                    session_id="mic" if label == "mic" else None, source_event=label)
                age = {"older": 30, "future": -1}.get(label, 4)
                with db.open_connection() as conn:
                    conn.execute("UPDATE follow_up_tasks SET created_at=?, booking_cancelled=? WHERE id=?",
                                 ((now - timedelta(hours=age)).isoformat(), label == "cancelled", task["id"]))
                    if label not in ("cancelled", "pending"):
                        conn.execute("INSERT INTO reservations VALUES (?, '2099-11-02', '2099-11-03', ?, '', '')",
                                     (task["id"], label))
            report = build_local_analytics(db, now=now)
            self.assertEqual(report["bookings"], {"requests": 3, "confirmed": 1, "conversion_rate": 33.3})
            self.assertEqual(report["highlights"]["booking_requests"], 3)
            self.assertEqual(report["tools"]["total"], 0)
            self.assertEqual(report["previous"]["bookings"]["conversion_rate"], 100)
            with db.open_connection() as conn:
                conn.execute("DELETE FROM reservations WHERE event_id = 'confirmed'")
            self.assertEqual(build_local_analytics(db, now=now)["bookings"]["conversion_rate"], 0)

    def test_inbox_includes_older_open_work_beyond_history_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "db")
            db.create_session("test", "openai", "test_call", "completed", "")
            old = db.create_follow_up_task(type="callback", title="old", summary="", status="in_progress")
            for _ in range(100):
                db.create_follow_up_task(type="customer_request", title="new", summary="")
            db.create_follow_up_task(type="callback", title="mock", summary="", session_id="test")
            with db.open_connection() as conn:
                conn.execute("DELETE FROM sessions WHERE id = 'test'")
            db = Database(db.path)
            self.assertEqual(len(db.list_follow_up_tasks()), 100)
            rows = db.list_follow_up_tasks(include_open=True)
            self.assertEqual(len(rows), 102)
            self.assertEqual(rows[-1]["id"], old["id"])
            self.assertTrue(next(row for row in rows if row["title"] == "mock")["is_test"])
            self.assertFalse(rows[-1]["is_test"])

    def test_builds_owner_facing_metrics_for_window(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "test.sqlite3")
            now = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)

            answered_call = db.create_phone_call("twilio", "CA-answered", "+15550000001", "+15552223333")
            failed_call = db.create_phone_call("twilio", "CA-failed", "+15550000002", "+15552223333")
            old_call = db.create_phone_call("twilio", "CA-old", "+15550000003", "+15552223333")

            db.create_follow_up_task(type="booking_request", title="Booking", summary="Needs staff review")
            db.create_follow_up_task(type="callback", title="Callback", summary="Call back", status="done")
            db.create_follow_up_task(type="provider_failure", title="Provider failed", summary="Provider error", priority="high")
            old_task = db.create_follow_up_task(type="customer_request", title="Old", summary="Old request")

            db.add_tool_call("transfer_call", {"target": "front desk"}, {"status": "logged"}, "completed", "session-1")
            db.add_tool_call("create_booking", {"customer_name": "Ana"}, {"status": "captured"}, "completed", "session-1")
            db.add_tool_call("business_info_lookup", {"query": "hours"}, None, "failed", "session-1", "lookup failed")
            db.add_tool_call("transfer_call", {"target": "old"}, {"status": "logged"}, "completed", "old-session")

            with db.open_connection() as connection:
                connection.execute("UPDATE follow_up_tasks SET created_at = ?", (now.isoformat(),))
                connection.execute("UPDATE tool_calls SET started_at = ?", (now.isoformat(),))
                connection.execute(
                    """
                    UPDATE phone_calls
                    SET session_id = ?, status = ?, started_at = ?, answered_at = ?, ended_at = ?, ended_reason = ?
                    WHERE id = ?
                    """,
                    (
                        "session-1",
                        "completed",
                        "2026-07-01T11:50:00+00:00",
                        "2026-07-01T11:51:00+00:00",
                        "2026-07-01T12:00:00+00:00",
                        "agent_hung_up",
                        answered_call,
                    ),
                )
                connection.execute(
                    """
                    UPDATE phone_calls
                    SET status = ?, started_at = ?, ended_at = ?, ended_reason = ?, error_message = ?
                    WHERE id = ?
                    """,
                    (
                        "failed",
                        "2026-07-01T10:00:00+00:00",
                        "2026-07-01T10:01:00+00:00",
                        "provider_error",
                        "quota",
                        failed_call,
                    ),
                )
                connection.execute(
                    """
                    UPDATE phone_calls
                    SET status = ?, started_at = ?, ended_at = ?, ended_reason = ?
                    WHERE id = ?
                    """,
                    (
                        "completed",
                        "2026-05-01T10:00:00+00:00",
                        "2026-05-01T10:05:00+00:00",
                        "caller_hung_up",
                        old_call,
                    ),
                )
                connection.execute(
                    "UPDATE follow_up_tasks SET created_at = ?, updated_at = ? WHERE id = ?",
                    ("2026-05-01T10:00:00+00:00", "2026-05-01T10:00:00+00:00", old_task["id"]),
                )
                connection.execute(
                    "UPDATE tool_calls SET started_at = ?, ended_at = ? WHERE session_id = ?",
                    ("2026-05-01T10:00:00+00:00", "2026-05-01T10:00:00+00:00", "old-session"),
                )

            analytics = build_local_analytics(db, "24h", now=now)

            self.assertEqual(analytics["window"], "24h")
            self.assertEqual(analytics["calls"]["total"], 2)
            self.assertEqual(analytics["calls"]["answered"], 1)
            self.assertEqual(analytics["calls"]["failed_or_error"], 1)
            self.assertEqual(analytics["calls"]["average_duration_seconds"], 330)
            self.assertEqual(analytics["calls"]["by_outcome"]["agent_hung_up"], 1)
            self.assertEqual(analytics["calls"]["by_outcome"]["provider_error"], 1)
            self.assertEqual(analytics["tasks"]["total"], 3)
            self.assertEqual(analytics["tasks"]["open"], 2)
            self.assertEqual(analytics["tasks"]["completed"], 1)
            self.assertEqual(analytics["highlights"]["booking_requests"], 1)
            self.assertEqual(analytics["highlights"]["callbacks"], 1)
            self.assertEqual(analytics["highlights"]["transfer_requests"], 1)
            self.assertEqual(analytics["highlights"]["provider_failures"], 1)
            self.assertEqual(analytics["tools"]["total"], 3)
            self.assertEqual(analytics["tools"]["failed"], 1)
            self.assertEqual(analytics["tools"]["by_tool"]["transfer_call"], 1)

    def test_rejects_unknown_window(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            db = Database(Path(tmp) / "test.sqlite3")

            with self.assertRaises(ValueError):
                build_local_analytics(db, "90d")

    def test_analytics_route_uses_current_database(self) -> None:
        original_db = main.db
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                main.db = Database(Path(tmp) / "test.sqlite3")
                main.db.create_phone_call("twilio", "CA-route", "+15550000001", "+15552223333")

                response = asyncio.run(main.local_analytics("24h"))

                self.assertEqual(response["analytics"]["calls"]["total"], 1)
        finally:
            main.db = original_db


if __name__ == "__main__":
    unittest.main()
