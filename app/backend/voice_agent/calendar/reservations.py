"""Owner-approved reservations for one shared calendar per business."""
import json
import re
from contextlib import nullcontext
import uuid
from datetime import UTC, datetime, timedelta
from threading import RLock
from urllib.parse import quote
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

from voice_agent.phone.twilio import TwilioPhoneAdapter
from voice_agent.storage.database import Database

lock = RLock()


def calendar_settings(db):
    return json.loads(db.get_setting("google_calendar", "{}"))


def google_session(config):
    info = config["credentials"]
    if (info.get("type") != "service_account"
            or info.get("token_uri") != "https://oauth2.googleapis.com/token"
            or info.get("universe_domain", "googleapis.com") != "googleapis.com"):
        raise ValueError("Invalid Google credentials")
    auth = Credentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/calendar.events"])
    return AuthorizedSession(auth)


def events_url(config):
    return "https://www.googleapis.com/calendar/v3/calendars/" + quote(config["id"], safe="") + "/events"


def google_pages(session, config, start, end, fields):
    params = {"timeMin": start, "timeMax": end, "singleEvents": "true",
              "fields": f"items({fields}),nextPageToken,timeZone"}
    while True:
        res = session.get(events_url(config), params=params, timeout=8)
        res.raise_for_status()
        body = res.json()
        yield body
        if not body.get("nextPageToken"):
            return
        params["pageToken"] = body["nextPageToken"]


def overlaps_google(session, config, start, end, exclude=""):
    return any(e["id"] != exclude and e.get("transparency") != "transparent" and e.get("status") != "cancelled"
               for page in google_pages(session, config, start, end, "id,status,transparency")
               for e in page["items"])


EVENT_FIELDS = "id,status,start,end,transparency,recurrence,recurringEventId,etag"


def google_event(session, config, remote_id):
    response = session.get(events_url(config) + "/" + quote(remote_id, safe=""),
                           params={"fields": EVENT_FIELDS}, timeout=8)
    response.raise_for_status()
    event = response.json()
    if event["id"] != remote_id:
        raise ValueError("Unexpected calendar event")
    return event


def event_times(event):
    def utc(value):
        moment = datetime.fromisoformat(value["dateTime"])
        if not moment.tzinfo:
            raise ValueError("Missing calendar offset")
        return moment.astimezone(UTC).isoformat(timespec="seconds")

    start, end = utc(event["start"]), utc(event["end"])
    if end <= start:
        raise ValueError("Invalid calendar duration")
    return start, end


def timed_booking(event):
    return (event.get("status") == "confirmed" and not event.get("recurrence")
            and not event.get("recurringEventId") and "dateTime" in event.get("start", {})
            and "dateTime" in event.get("end", {}))


def configure_calendar(db, calendar_id, credentials):
    with lock:
        if calendar_id:
            try:
                config = {"id": calendar_id, "credentials": json.loads(credentials)}
                with google_session(config) as session:
                    res = session.get(events_url(config), params={"maxResults": 1, "fields": "accessRole"}, timeout=8)
                    res.raise_for_status()
                    if res.json()["accessRole"] not in {"owner", "writer"}:
                        raise ValueError()
            except Exception:
                raise HTTPException(400, "Check the service account JSON, Calendar ID and write access.") from None
        else:
            config = {}
        db.set_setting("google_calendar", json.dumps(config))
        return {"id": calendar_id}


def interval(start, end, tz):
    def parse(value):
        moment = datetime.fromisoformat(value)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=ZoneInfo(tz)) if tz else moment.astimezone()
            if moment.astimezone(UTC).astimezone(moment.tzinfo) != moment:
                raise ValueError("Invalid local time")
        return moment.astimezone(UTC).isoformat(timespec="seconds")
    a, b = parse(start), parse(end)
    if a >= b or a <= datetime.now(UTC).isoformat():
        raise ValueError("Choose a future time and a later end")
    return a, b


def overlaps_local(db, start, end, exclude=-1):
    with db.open_connection() as conn:
        return conn.execute(
            "SELECT 1 FROM reservations WHERE task_id != ? AND start < ? AND end > ? LIMIT 1",
            (exclude, end, start),
        ).fetchone() is not None


def available_candidates(db, slots):
    config = calendar_settings(db)
    tz = db.get_business_hours()["timezone"]
    result = []
    with google_session(config) if config else nullcontext() as session:
        for slot in slots:
            if not slot["start"] or not slot["end"]:
                if not config:
                    result.append(slot)
                continue
            try:
                start, end = interval(slot["start"], slot["end"], tz)
            except ValueError:
                continue
            if overlaps_local(db, start, end):
                continue
            if session and overlaps_google(session, config, start, end):
                continue
            result.append(slot)
    return result


def calendar_bounds(start: str, end: str):
    # Use the actual offsets at both boundaries: a DST week can last 169 hours.
    try:
        a, b = datetime.fromisoformat(start), datetime.fromisoformat(end)
        if not a.tzinfo or not b.tzinfo or not timedelta(0) < b - a <= timedelta(days=8):
            raise ValueError
        return a.astimezone(UTC).isoformat(), b.astimezone(UTC).isoformat()
    except (ValueError, OverflowError):
        raise HTTPException(400, "Choose a calendar range of up to eight days with timezone offsets.") from None


def schedule(db: Database, start: str, end: str):
    start, end = calendar_bounds(start, end)
    with db.open_connection() as conn:
        rows = conn.execute(
            """SELECT t.id, t.caller_name, t.caller_phone, t.title, t.summary, t.is_test,
                      r.start, r.end, r.event_id
               FROM reservations r JOIN follow_up_tasks t ON t.id = r.task_id
               WHERE r.start < ? AND r.end > ? ORDER BY r.start, t.id""", (end, start),
        )
        return [dict(row) for row in rows]


def reservation(db: Database, task_id: int):
    with db.open_connection() as conn:
        row = conn.execute("SELECT * FROM reservations WHERE task_id=?", (task_id,)).fetchone()
    return dict(row) if row else None


def manage(db, env_store, task_id, update):
    with lock:
        task = db.get_follow_up_task(task_id)
        if not task or task["type"] != "booking_request":
            raise HTTPException(404, "Booking request not found")
        previous = reservation(db, task_id)
        if (previous or {}).get("event_id", "") != update.version:
            raise HTTPException(409, "Booking changed. Reopen the request.")
        config = calendar_settings(db)
        # Connecting a calendar never migrates earlier local bookings.
        calendar_id = previous["calendar_id"] if previous else config.get("id", "")
        if calendar_id and calendar_id != config.get("id"):
            raise HTTPException(409, "Reconnect the original calendar for this booking.")
        phone = task["caller_phone"] or ""
        env = env_store.read()
        if update.sms and not (re.fullmatch(r"\+[1-9]\d{6,14}", phone) and env.get("TWILIO_PHONE_NUMBER")
                               and env.get("TWILIO_ACCOUNT_SID") and env.get("TWILIO_AUTH_TOKEN")):
            raise HTTPException(400, "Check the customer phone number and Twilio SMS settings.")
        if update.cancel:
            if not previous:
                raise HTTPException(409, "No active booking")
            start, end = previous["start"], previous["end"]
        else:
            try:
                start, end = interval(update.start, update.end, db.get_business_hours()["timezone"])
            except (ValueError, KeyError):
                raise HTTPException(400, "Choose valid future dates and check the business timezone.") from None
            if previous and start == previous["start"] and end == previous["end"]:
                raise HTTPException(409, "This time has already been confirmed.")
            if overlaps_local(db, start, end, task_id):
                raise HTTPException(409, "Time already booked.")
        remote_id = previous["remote_id"] if previous else uuid.uuid4().hex
        if config and (calendar_id or not update.cancel):
            try:
                with google_session(config) as session:
                    url = events_url(config)
                    if previous and calendar_id:
                        current = google_event(session, config, remote_id)
                        if not timed_booking(current) or event_times(current) != (previous["start"], previous["end"]):
                            raise HTTPException(409, "Refresh Google Calendar before editing.")
                        headers = {"If-Match": current["etag"]}
                    if update.cancel:
                        res = session.delete(url + "/" + remote_id, headers=headers, timeout=10)
                    else:
                        if overlaps_google(session, config, start, end, remote_id):
                            raise HTTPException(409, "Time unavailable in Google Calendar.")
                        data = {"start": {"dateTime": start}, "end": {"dateTime": end}}
                        if not calendar_id:
                            res = None
                        elif previous:
                            res = session.patch(url + "/" + remote_id, headers=headers, json=data, timeout=10)
                        else:
                            data.update(id=remote_id, summary=f"Listency booking #{task_id}")
                            res = session.post(url, json=data, timeout=10)
                    if res is not None:
                        if res.status_code == 412:
                            raise HTTPException(409, "Refresh Google Calendar before editing.")
                        res.raise_for_status()
            except HTTPException:
                raise
            except Exception:
                raise HTTPException(502, "Calendar update unverified. Check Google Calendar before retrying.") from None
        with db.open_connection() as conn:
            conn.execute("UPDATE follow_up_tasks SET booking_cancelled=? WHERE id=?", (update.cancel, task_id))
            if update.cancel:
                conn.execute("DELETE FROM reservations WHERE task_id=?", (task_id,))
            else:
                conn.execute("INSERT OR REPLACE INTO reservations(task_id,start,end,event_id,calendar_id,remote_id) VALUES(?,?,?,?,?,?)",
                             (task_id, start, end, uuid.uuid4().hex, calendar_id, remote_id))
        status = "cancelled" if update.cancel else "rescheduled" if previous else "confirmed"
        delivery = "off"
        if update.sms:
            try:
                tz = db.get_business_hours()["timezone"]
                when = datetime.fromisoformat(start).astimezone(ZoneInfo(tz) if tz else None)
                text = f"{db.get_business_profile()['name']}: Booking {status} for {when:%Y-%m-%d %H:%M %Z}."
                TwilioPhoneAdapter()._request(env, "POST", f"/2010-04-01/Accounts/{env['TWILIO_ACCOUNT_SID']}/Messages.json",
                                             {"From": env["TWILIO_PHONE_NUMBER"], "To": phone, "Body": text})
                delivery = "queued"
            except Exception:
                delivery = "failed"
        db.add_log("info", "booking_" + status, f"Booking #{task_id} {status}. SMS: {delivery}", {"session_id": task["session_id"]})
        return {"booking": reservation(db, task_id), "sms": delivery}
