import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from fastapi import HTTPException
from requests import HTTPError

from voice_agent import main
from voice_agent.calendar import google_sync, reservations as calendar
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
        def fetch(url, **kwargs):
            event = {"id": saved["remote_id"], "status": "confirmed", "etag": '"v1"',
                     "start": {"dateTime": saved["start"]}, "end": {"dateTime": saved["end"]}}
            response = Mock()
            response.json.return_value = {"items": []} if url.endswith("/events") else event
            return response
        session.get.side_effect = fetch
        send.side_effect = OSError()
        moved = self.change(version=saved["event_id"], start="2099-03-02T10:30Z", sms=True)
        self.assertEqual(moved["sms"], "failed")
        session.patch.assert_called_once()
        self.assertEqual(session.patch.call_args.kwargs["headers"], {"If-Match": '"v1"'})
        saved = moved["booking"]
        self.change(version=moved["booking"]["event_id"], cancel=True)
        session.delete.assert_called_once()
        send.assert_called_once()


class CalendarSyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.db = Database(Path(tmp.name) / "db")
        self.env = Mock()
        self.db.set_setting("google_calendar", '{"id":"shop"}')
        google = self.enterContext(patch.object(calendar, "google_session"))
        self.session = google.return_value.__enter__.return_value
        self.session.get.return_value.json.return_value = {"items": []}
        task = self.db.create_follow_up_task(type="booking_request", title="Alex", summary="")
        self.task_id = task["id"]
        update = main.BookingChange(start="2099-03-02T10:00Z", end="2099-03-02T11:00Z")
        self.saved = calendar.manage(self.db, self.env, self.task_id, update)["booking"]
        self.event = {"id": self.saved["remote_id"], "status": "confirmed", "etag": '"v2"',
                      "start": {"dateTime": "2099-03-02T14:00:00+02:00"},
                      "end": {"dateTime": "2099-03-02T15:00:00+02:00"}}

    def sync(self):
        return google_sync.sync(self.db, "2099-03-02T00:00Z", "2099-03-03T00:00Z")

    def responses(self, *bodies):
        self.session.get.return_value.json.side_effect = bodies

    def test_changes_are_idempotent_and_busy_data_is_private(self):
        first = {"items": [self.event, dict(self.event, id="free", transparency="transparent")],
                 "nextPageToken": "more"}
        second = {"timeZone": "America/New_York", "items": [dict(self.event, id="private", summary="Secret"),
                            {"id": "day", "status": "confirmed", "start": {"date": "2099-03-02"},
                             "end": {"date": "2099-03-03"}}]}
        self.responses(first, second, first, second)
        result = self.sync()
        self.assertEqual(result["changed"], [self.task_id])
        self.assertEqual(result["busy"], [
            {"start": "2099-03-02T12:00:00+00:00", "end": "2099-03-02T13:00:00+00:00"},
            {"start": "2099-03-02T05:00:00+00:00", "end": "2099-03-03T05:00:00+00:00"},
        ])
        self.assertEqual(result["conflicts"], [self.task_id])
        current = calendar.reservation(self.db, self.task_id)
        self.assertNotEqual(current["event_id"], self.saved["event_id"])
        self.assertEqual(self.sync()["changed"], [])
        self.assertEqual(calendar.reservation(self.db, self.task_id), current)
        self.session.patch.assert_not_called()

    def test_missing_event_checked_by_id_before_cancellation(self):
        self.responses({"items": []}, TimeoutError())
        with self.assertRaises(HTTPException):
            self.sync()
        self.assertEqual(calendar.reservation(self.db, self.task_id), self.saved)
        self.responses({"items": []}, {"id": self.event["id"], "status": "cancelled"})
        self.assertEqual(self.sync()["cancelled"], [self.task_id])
        self.assertIsNone(calendar.reservation(self.db, self.task_id))
        self.assertTrue(self.db.list_follow_up_tasks()[0]["booking_cancelled"])
        self.session.delete.assert_not_called()

    def test_unverified_missing_event_keeps_local_booking_and_other_busy_data(self):
        self.responses({"items": [dict(self.event, id="external")]})
        self.session.get.return_value.raise_for_status.side_effect = [
            None, HTTPError(response=Mock(status_code=404)),
        ]
        result = self.sync()
        self.assertEqual(result["conflicts"], [self.task_id])
        self.assertEqual(len(result["busy"]), 1)
        self.assertEqual(calendar.reservation(self.db, self.task_id), self.saved)

    def test_move_outside_visible_week(self):
        moved = dict(self.event, start={"dateTime": "2099-04-01T10:00Z"}, end={"dateTime": "2099-04-01T11:00Z"})
        self.responses({"items": []}, moved)
        self.assertEqual(self.sync()["changed"], [self.task_id])
        self.assertEqual(calendar.reservation(self.db, self.task_id)["start"], "2099-04-01T10:00:00+00:00")

    def test_conflicting_move_does_not_overwrite_local_slot(self):
        task = self.db.create_follow_up_task(type="booking_request", title="Other", summary="")
        self.db.set_setting("google_calendar", "{}")
        self.assertFalse(self.sync()["connected"])
        calendar.manage(self.db, self.env, task["id"],
                        main.BookingChange(start="2099-03-02T12:30Z", end="2099-03-02T13:30Z"))
        self.db.set_setting("google_calendar", '{"id":"shop"}')
        self.responses({"items": [self.event]})
        self.assertCountEqual(self.sync()["conflicts"], [self.task_id, task["id"]])
        self.assertEqual(calendar.reservation(self.db, self.task_id), self.saved)

    def test_stale_local_edit_and_etag_mismatch_are_rejected(self):
        current = dict(self.event, start={"dateTime": self.saved["start"]}, end={"dateTime": self.saved["end"]})
        self.responses(self.event, current)
        self.session.delete.return_value.status_code = 412
        for _ in range(2):
            with self.assertRaises(HTTPException) as error:
                calendar.manage(self.db, self.env, self.task_id,
                                main.BookingChange(version=self.saved["event_id"], cancel=True))
            self.assertEqual(error.exception.status_code, 409)
            self.assertEqual(calendar.reservation(self.db, self.task_id), self.saved)
        self.session.delete.assert_called_once()
