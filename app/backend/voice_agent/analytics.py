from __future__ import annotations

from datetime import UTC, datetime, timedelta
from sqlite3 import Connection
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from voice_agent.storage.database import Database

WINDOWS: dict[str, timedelta] = {
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}

OUTCOME_KEYS = [
    "active",
    "agent_hung_up",
    "backend_shutdown",
    "caller_hung_up",
    "completed",
    "failed",
    "network_error",
    "provider_error",
    "timeout_5_minutes",
    "timeout",
    "transferred",
    "transferring",
    "unknown",
]

TASK_TYPES = [
    "booking_request",
    "callback",
    "customer_request",
    "provider_failure",
    "transfer_failed",
    "unresolved_question",
]


def _business_zone(db: Database) -> ZoneInfo | None:
    name = db.get_business_hours()["timezone"]
    try:
        return ZoneInfo(name) if name else None
    except (ZoneInfoNotFoundError, ValueError):
        return None


def build_daily_calls(db: Database, *, now: datetime | None = None) -> dict[str, Any]:
    current = (now or datetime.now(UTC)).astimezone(UTC)
    zone = _business_zone(db)
    local = current.astimezone(zone)
    # A naive midnight uses the computer's local timezone, including DST at midnight.
    midnight = datetime.combine(local.date(), datetime.min.time(), tzinfo=zone).astimezone(UTC)
    hourly = [0] * 24
    answered = 0
    with db.open_connection() as conn:
        rows = conn.execute(
            "SELECT started_at, answered_at, session_id FROM phone_calls WHERE started_at BETWEEN ? AND ?",
            (midnight.isoformat(), current.isoformat()),
        )
        for row in rows:
            hour = datetime.fromisoformat(row["started_at"]).astimezone(zone).hour
            hourly[hour] += 1
            if row["answered_at"] or row["session_id"]:
                answered += 1
    return {"total": sum(hourly), "answered": answered, "hourly": hourly,
            "generated_at": current.isoformat(), "timezone": zone.key if zone else ""}


def build_local_analytics(db: Database, window: str = "24h", *, now: datetime | None = None) -> dict[str, Any]:
    if window not in WINDOWS:
        raise ValueError(f"Unsupported analytics window: {window}")

    current = (now or datetime.now(tz=UTC)).astimezone(UTC)
    zone = _business_zone(db)
    with db.open_connection() as conn:
        conn.execute("BEGIN")
        report = _period(conn, window, current, zone, include_end=True)
        report["previous"] = _period(conn, window, current - WINDOWS[window], zone, include_end=False)
    return report


def _period(conn: Connection, window: str, current: datetime, zone: ZoneInfo | None, *, include_end: bool):
    since = current - WINDOWS[window]
    bounds = (since.isoformat(), current.isoformat())
    # The shared boundary belongs to the newer period only.
    upper = "<=" if include_end else "<"
    calls = conn.execute(
        f"""SELECT started_at, answered_at, session_id, status, ended_at, ended_reason
            FROM phone_calls WHERE started_at >= ? AND started_at {upper} ?""", bounds,
    )
    tasks = conn.execute(
        f"""SELECT t.status, t.type, r.task_id IS NOT NULL AND NOT t.booking_cancelled AS confirmed
            FROM follow_up_tasks t LEFT JOIN reservations r ON r.task_id = t.id
            WHERE t.created_at >= ? AND t.created_at {upper} ? AND t.is_test = 0
              AND COALESCE(t.source_event, '') != 'manual_booking'""", bounds,
    )
    tool_calls = conn.execute(
        f"""SELECT c.tool_name, c.status FROM tool_calls c
            LEFT JOIN sessions s ON s.id = c.session_id
            WHERE c.started_at >= ? AND c.started_at {upper} ?
              AND COALESCE(s.mode, '') != 'test_call'""", bounds,
    )
    # Trend bins measure elapsed time. Hourly bins combine repeated local hours.
    trend = [0] * (24 if window == "24h" else WINDOWS[window].days)
    step = WINDOWS[window] / len(trend)
    hourly = [0] * 24

    call_outcomes = {key: 0 for key in OUTCOME_KEYS}
    durations = []
    answered = 0
    active = 0
    missed = 0
    for row in calls:
        call = dict(row)
        started = _parse_timestamp(call["started_at"])
        if started is None:
            continue
        trend[min(len(trend) - 1, (started - since) // step)] += 1
        hourly[started.astimezone(zone).hour] += 1
        outcome = _call_outcome(call)
        if outcome == "failed" and call["ended_reason"] in {"busy", "no-answer", "canceled", "not_ready"}:
            missed += 1
        call_outcomes[outcome] = call_outcomes.get(outcome, 0) + 1
        if call.get("answered_at") or call.get("session_id"):
            answered += 1
        if outcome in {"active", "transferring"}:
            active += 1
        duration = _duration_seconds(call)
        if duration is not None:
            durations.append(duration)

    task_statuses: dict[str, int] = {"new": 0, "in_progress": 0, "done": 0, "dismissed": 0}
    task_types = {key: 0 for key in TASK_TYPES}
    confirmed = 0
    for task in tasks:
        status = task["status"] or "unknown"
        task_statuses[status] = task_statuses.get(status, 0) + 1
        task_type = task["type"] or "unknown"
        task_types[task_type] = task_types.get(task_type, 0) + 1
        if task_type == "booking_request" and task["confirmed"]:
            confirmed += 1
    requests = task_types["booking_request"]

    tool_counts: dict[str, int] = {}
    tool_failures = 0
    for tool_call in tool_calls:
        tool_name = tool_call["tool_name"] or "unknown"
        tool_counts[tool_name] = tool_counts.get(tool_name, 0) + 1
        if tool_call["status"] != "completed":
            tool_failures += 1

    provider_failure_outcomes = (
        call_outcomes.get("provider_error", 0)
        + call_outcomes.get("network_error", 0)
        + call_outcomes.get("failed", 0)
    )
    transfer_outcomes = call_outcomes.get("transferred", 0) + call_outcomes.get("transferring", 0)

    return {
        "window": window,
        "since": since.isoformat(),
        "generated_at": current.isoformat(),
        "timezone": zone.key if zone else "",
        "trend": trend,
        "hourly": hourly,
        "bookings": {
            "requests": requests,
            "confirmed": confirmed,
            "conversion_rate": round(100 * confirmed / requests, 1) if requests else None,
        },
        "calls": {
            "total": sum(trend),
            "answered": answered,
            "active": active,
            "failed_or_error": (
                provider_failure_outcomes
                + call_outcomes.get("backend_shutdown", 0)
                + call_outcomes.get("unknown", 0)
            ),
            "average_duration_seconds": round(sum(durations) / len(durations)) if durations else 0,
            "longest_duration_seconds": max(durations) if durations else 0,
            "by_outcome": call_outcomes,
        },
        "tasks": {
            "total": sum(task_statuses.values()),
            "open": task_statuses.get("new", 0) + task_statuses.get("in_progress", 0),
            "completed": task_statuses.get("done", 0),
            "dismissed": task_statuses.get("dismissed", 0),
            "by_status": task_statuses,
            "by_type": task_types,
        },
        "tools": {
            "total": sum(tool_counts.values()),
            "failed": tool_failures,
            "by_tool": tool_counts,
        },
        "highlights": {
            "booking_requests": task_types.get("booking_request", 0),
            "callbacks": task_types.get("callback", 0),
            "customer_requests": task_types.get("customer_request", 0),
            "unresolved_questions": task_types.get("unresolved_question", 0),
            "transfer_requests": max(tool_counts.get("transfer_call", 0), transfer_outcomes),
            "transfer_failures": task_types.get("transfer_failed", 0),
            "provider_failures": max(task_types.get("provider_failure", 0), provider_failure_outcomes - missed),
        },
    }


def _call_outcome(call: dict[str, Any]) -> str:
    status = str(call.get("status") or "").strip()
    ended_reason = str(call.get("ended_reason") or "").strip()
    if status in {"active", "transferring", "transferred"}:
        return status
    if ended_reason in {
        "agent_hung_up",
        "backend_shutdown",
        "caller_hung_up",
        "network_error",
        "provider_error",
        "timeout_5_minutes",
        "timeout",
    }:
        return ended_reason
    if status in {"completed", "failed"}:
        return status
    return "unknown"


def _duration_seconds(call: dict[str, Any]) -> int | None:
    started = _parse_timestamp(call.get("started_at"))
    ended = _parse_timestamp(call.get("ended_at"))
    if not started or not ended:
        return None
    return max(0, round((ended - started).total_seconds()))


def _parse_timestamp(value: Any) -> datetime | None:
    if not value:
        return None
    raw = str(value)
    normalized = f"{raw[:-1]}+00:00" if raw.endswith("Z") else raw
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)
