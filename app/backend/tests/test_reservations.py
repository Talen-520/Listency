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
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Database(Path(tmp.name) / "db")
        self.ids = [self.db.create_follow_up_task(type="booking_request", title=name, summary="",
                    caller_phone="+15551234567")["id"] for name in ("one", "two")]
        self.env = Mock()
        self.env.read.return_value = dict(TWILIO_ACCOUNT_SID="AC1", TWILIO_AUTH_TOKEN="demo", TWILIO_PHONE_NUMBER="+15550000000")
        self.times = {"start": "2099-03-02T10:00Z", "end": "2099-03-02T11:00Z"}

    def change(self, index=0, **changes):
        return calendar.manage(self.db, self.env, self.ids[index], main.BookingChange(**(self.times | changes)))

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
