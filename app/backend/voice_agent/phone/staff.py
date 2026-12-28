import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, ConfigDict

from voice_agent.core.business_hours import resolve_business_hours
from voice_agent.phone.base import PhoneConfigError
from voice_agent.storage.database import Database

TIME = r"^([01][0-9]|2[0-3]):[0-5][0-9]$"
NUMBER = r"^\+[1-9][0-9]{6,14}$"


class Staff(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80, pattern=r"^[^\r\n]+$")
    department: str = Field(default="", max_length=80, pattern=r"^[^\r\n]*$")
    phone: str = Field(pattern=NUMBER)
    start: str = Field(pattern=TIME)
    end: str = Field(pattern=TIME)


def directory(db: Database) -> list[Staff]:
    return [Staff.model_validate(item) for item in json.loads(db.get_setting("staff", "[]"))]


def resolve_number(db: Database, target: str, default: str, now: datetime | None = None) -> str:
    hours = resolve_business_hours(db.get_business_hours(), now)
    if "transfer_call" not in hours["allowed_tools"]:
        raise PhoneConfigError("Transfers are unavailable after hours. Offer a callback.")
    key = target.strip().casefold()
    people = directory(db)
    matches = [p for p in people if p.name.casefold() == key]
    if not matches and key:
        matches = [p for p in people if p.department.casefold() == key]
    if matches and hours["is_open"]:
        zone = ZoneInfo(hours["timezone"]) if hours["timezone"] else None
        current = (now.astimezone(zone) if now else datetime.now(zone)).strftime("%H:%M")
        for p in matches:
            if (p.start <= current < p.end if p.start < p.end else current >= p.start or current < p.end):
                return p.phone
        raise PhoneConfigError("Staff off duty. Offer a callback.")
    fallback = hours["transfer_target"] or default
    if not re.fullmatch(NUMBER, fallback.strip()):
        raise PhoneConfigError("No configured transfer number. Offer a callback.")
    return fallback.strip()
