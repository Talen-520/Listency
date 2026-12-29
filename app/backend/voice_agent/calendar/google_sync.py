"""Reconcile only Listency-owned events intersecting the visible calendar."""
import uuid
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from requests import HTTPError

from voice_agent.calendar import reservations as bookings


def _linked(db, calendar_id):
    with db.open_connection() as conn:
        rows = conn.execute("SELECT * FROM reservations WHERE calendar_id = ?", (calendar_id,))
        return {row["remote_id"]: dict(row) for row in rows}


def _busy(event, zone):
    if event.get("status") == "cancelled" or event.get("transparency") == "transparent":
        return None
    if "date" in event["start"]:
        # Google's all-day end date is exclusive in the calendar's own zone.
        def midnight(key):
            date = datetime.fromisoformat(event[key]["date"])
            return date.replace(tzinfo=ZoneInfo(zone)).astimezone(UTC).isoformat()
        return {"start": midnight("start"), "end": midnight("end")}
    start, end = bookings.event_times(event)
    return {"start": start, "end": end}


def _apply(db, linked, events, zone, missing):
    busy = []
    conflicts = list(missing)
    changed = []
    cancelled = []
    with db.open_connection() as conn:
        for remote_id, event in events.items():
            row = linked.get(remote_id)
            if row and event["status"] == "cancelled":
                task_id = row["task_id"]
                conn.execute("DELETE FROM reservations WHERE task_id = ?", (task_id,))
                conn.execute("UPDATE follow_up_tasks SET booking_cancelled=1 WHERE id=?", (task_id,))
                cancelled.append(task_id)

        for remote_id, event in events.items():
            if event["status"] == "cancelled":
                continue
            row = linked.get(remote_id)
            if row:
                task_id = row["task_id"]
                if bookings.timed_booking(event):
                    start, end = bookings.event_times(event)
                    if (start, end) == (row["start"], row["end"]):
                        continue
                    collision = conn.execute(
                        "SELECT 1 FROM reservations WHERE task_id != ? AND start < ? AND end > ? LIMIT 1",
                        (task_id, end, start),
                    ).fetchone()
                    if not collision:
                        conn.execute("UPDATE reservations SET start=?, end=?, event_id=? WHERE task_id=?",
                                     (start, end, uuid.uuid4().hex, task_id))
                        changed.append(task_id)
                        continue
                # An unsupported or conflicting edit must not free the old slot.
                conflicts.append(task_id)
            slot = _busy(event, zone)
            if slot:
                busy.append(slot)

        # A separate Google event can also overlap an otherwise unchanged booking.
        for slot in busy:
            rows = conn.execute("SELECT task_id FROM reservations WHERE start < ? AND end > ?",
                                (slot["end"], slot["start"]))
            conflicts.extend(row["task_id"] for row in rows if row["task_id"] not in conflicts)

    if cancelled or changed:
        db.add_log("info", "google_calendar_sync",
                   f"Google Calendar: {len(changed)} rescheduled, {len(cancelled)} cancelled.",
                   {"rescheduled": changed, "cancelled": cancelled})
    return {"connected": True, "busy": busy, "conflicts": conflicts, "changed": changed, "cancelled": cancelled}


def sync(db, start, end):
    start, end = bookings.calendar_bounds(start, end)
    with bookings.lock:
        config = bookings.calendar_settings(db)
        if not config:
            return {"connected": False, "busy": [], "conflicts": [], "changed": [], "cancelled": []}
        linked = _linked(db, config["id"])

    # Never hold the booking lock or a database transaction across network I/O.
    try:
        with bookings.google_session(config) as session:
            events = {}
            missing = []
            zone = db.get_business_hours()["timezone"] or "UTC"
            for page in bookings.google_pages(session, config, start, end, bookings.EVENT_FIELDS):
                zone = page.get("timeZone") or zone
                events.update((e["id"], e) for e in page["items"])
            for remote_id, row in linked.items():
                if row["start"] < end and row["end"] > start and remote_id not in events:
                    # Absence is not deletion: it may have moved to a different week.
                    try:
                        events[remote_id] = bookings.google_event(session, config, remote_id)
                    except HTTPError as exc:
                        if exc.response is None or exc.response.status_code not in (404, 410):
                            raise
                        missing.append(row["task_id"])
    except Exception:
        raise HTTPException(502, "Could not verify Google Calendar.") from None

    with bookings.lock:
        if config != bookings.calendar_settings(db) or linked != _linked(db, config["id"]):
            raise HTTPException(409, "Calendar changed during refresh. Retry.")
        try:
            return _apply(db, linked, events, zone, missing)
        except (KeyError, TypeError, ValueError, OverflowError):
            raise HTTPException(502, "Invalid Google Calendar response.") from None
