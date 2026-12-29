import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from fastapi import HTTPException

from voice_agent import main
from voice_agent.calendar import reservations as calendar
from voice_agent.storage.database import Database


class ReservationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.db = Database(Path(tmp.name) / "db")
        self.ids = [self.db.create_follow_up_task(type="booking_request", title=name, summary="",
                    caller_phone="+15551234567")["id"] for name in ("one", "two")]
        self.env = Mock()
        self.env.read.return_value = dict(TWILIO_ACCOUNT_SID="AC1", TWILIO_AUTH_TOKEN="demo", TWILIO_PHONE_NUMBER="+15550000000")
        self.times = {"start": "2099-03-02T10:00Z", "end": "2099-03-02T11:00Z"}

    def change(self, index=0, **changes):
        return calendar.manage(self.db, self.env, self.ids[index], main.BookingChange(**(self.times | changes)))

    def test_schedule_overlap_and_offsets(self):
        saved = self.change()["booking"]
        def window(start, end):
            return calendar.schedule(self.db, "2099-03-02T" + start, "2099-03-02T" + end)

        self.assertEqual(window("09:00Z", "10:00Z"), [])
        self.assertEqual(window("11:00Z", "12:00Z"), [])
        self.assertEqual(window("12:30+02:00", "13:30+02:00")[0]["id"], self.ids[0])
        self.change(version=saved["event_id"], cancel=True)
        self.assertEqual(window("10:00Z", "11:00Z"), [])
        for end in ("bad", "2099-03-03T00:00", "2099-03-02T10:00Z", "2099-03-12T00:00Z"):
            with self.assertRaises(HTTPException) as error:
                calendar.schedule(self.db, self.times["start"], end)
            self.assertEqual(error.exception.status_code, 400)

    def test_dst_week_and_invalid_manual_request(self):
        self.assertEqual(calendar.schedule(self.db, "2026-10-26T00:00-04:00", "2026-11-02T00:00-05:00"), [])
        with patch.object(main, "db", self.db), patch.object(main, "env_store", self.env):
            for name, times in (("  ", self.times), ("Kim", dict(start="bad", end="bad"))):
                with self.assertRaises(HTTPException) as error:
                    main.create_reservation(main.ManualBooking(name=name, **times))
                self.assertEqual(error.exception.status_code, 400)
            self.assertEqual(len(self.db.list_follow_up_tasks()), 2)

    def test_manual_booking_across_midnight_outside_recent_inbox(self):
        times = dict(start="2099-03-01T23:45Z", end="2099-03-02T00:30Z")
        entry = main.ManualBooking(name=" Kim ", notes="Consultation", **times)
        with patch.object(main, "db", self.db), patch.object(main, "env_store", self.env):
            result = main.create_reservation(entry)
            self.assertEqual(result["sms"], "off")
            task_id = result["booking"]["task_id"]
            self.assertEqual(self.db.get_follow_up_task(task_id)["status"], "done")
            with self.assertRaises(HTTPException) as conflict:
                main.create_reservation(entry)
            self.assertEqual(conflict.exception.status_code, 409)
            self.assertEqual(len(self.db.list_follow_up_tasks()), 3)
            for _ in range(101):
                self.db.create_follow_up_task(type="booking_request", title="other", summary="")
            rows = main.calendar_schedule("2099-03-02T00:00Z", "2099-03-03T00:00Z")["bookings"]
            self.assertEqual([(row["id"], row["caller_name"]) for row in rows], [(task_id, "Kim")])
            self.assertNotIn("remote_id", rows[0])

    def test_conflict_version_and_cancellation(self):
        saved = self.change()["booking"]
        task = next(row for row in self.db.list_follow_up_tasks() if row["id"] == self.ids[0])
        self.assertTrue(task["has_reservation"])
        with self.assertRaises(HTTPException):
            self.change(1)
        with self.assertRaises(HTTPException):
            self.change(cancel=True)
        self.assertEqual(calendar.available_candidates(self.db, [self.times]), [])
        self.assertIsNone(self.change(version=saved["event_id"], cancel=True)["booking"])
        task = next(row for row in self.db.list_follow_up_tasks() if row["id"] == self.ids[0])
        self.assertTrue(task["booking_cancelled"])
        self.assertFalse(task["has_reservation"])
        self.assertEqual(task["status"], "new")
        self.assertEqual(calendar.available_candidates(self.db, [self.times]), [self.times])
        self.assertFalse(calendar.available_candidates(self.db, [dict(start="2020-01-01", end="2020-01-02")]))

    @patch.object(calendar, "google_session")
    def test_local_booking_stays_local_after_connecting(self, google):
        saved = self.change()["booking"]
        self.db.set_setting("google_calendar", '{"id":"shop"}')
        session = google.return_value.__enter__.return_value
        session.get.return_value.json.return_value = {"items": []}
        moved = self.change(version=saved["event_id"], start="2099-03-02T10:30Z")["booking"]
        self.assertEqual(moved["calendar_id"], "")
        session.get.assert_called_once()
        session.patch.assert_not_called()
        self.change(version=moved["event_id"], cancel=True)
        session.delete.assert_not_called()

    @patch.object(calendar, "google_session")
    def test_google_failure_does_not_confirm(self, google):
        self.db.set_setting("google_calendar", '{"id":"shop"}')
        session = google.return_value.__enter__.return_value
        session.get.return_value.json.return_value = {"items": []}
        session.post.side_effect = TimeoutError()
        with self.assertRaises(HTTPException) as error:
            self.change()
        self.assertEqual(error.exception.status_code, 502)
        self.assertIsNone(calendar.reservation(self.db, self.ids[0]))

    @patch.object(calendar.TwilioPhoneAdapter, "_request")
    @patch.object(calendar, "google_session")
    def test_remote_booking_flow(self, google, send):
        session = google.return_value.__enter__.return_value
        session.get.return_value.json.return_value = {"items": [{"id": "busy"}]}
        self.db.set_setting("google_calendar", '{"id":"shop"}')
        with self.assertRaises(HTTPException):
            self.change()
        session.post.assert_not_called()
        session.get.return_value.json.return_value = {"items": []}
        saved = self.change()["booking"]
        session.post.assert_called_once()
        send.assert_not_called()
        send.side_effect = OSError()
        moved = self.change(version=saved["event_id"], start="2099-03-02T10:30Z", sms=True)
        self.assertEqual(moved["sms"], "failed")
        session.patch.assert_called_once()
        self.change(version=moved["booking"]["event_id"], cancel=True)
        session.delete.assert_called_once()
        send.assert_called_once()
