"""Typed access to the editable Event_Settings values."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.constants import SETTINGS_DEFAULTS
from app.utils.text import format_event_date, format_event_time, ordinal


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return date.fromisoformat(SETTINGS_DEFAULTS["Event_Date"])


def _parse_time(value: str) -> time:
    try:
        return time.fromisoformat(value.strip())
    except ValueError:
        return time.fromisoformat(SETTINGS_DEFAULTS["Event_Time"])


def _zone(value: str) -> ZoneInfo:
    try:
        return ZoneInfo(value.strip())
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(SETTINGS_DEFAULTS["Event_Timezone"])


def parse_aware(value: str, fallback_tz: ZoneInfo) -> datetime | None:
    if not value or not value.strip():
        return None
    try:
        dt = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=fallback_tz)
    return dt


@dataclass
class EventInfo:
    celebrant_name: str
    age: int
    title: str
    subtitle: str
    start: datetime
    timezone: str
    venue: str
    dress_code: str
    rsvp_deadline: datetime | None
    link_expiry: datetime | None
    published: bool
    sample_approved: bool
    raw: dict[str, str]

    @property
    def date_display(self) -> str:
        return format_event_date(self.start.date())

    @property
    def time_display(self) -> str:
        return format_event_time(self.start.timetz())

    @property
    def age_ordinal(self) -> str:
        return ordinal(self.age)

    @property
    def venue_name(self) -> str:
        return self.venue.split(",", 1)[0].strip()

    @property
    def venue_detail(self) -> str:
        parts = self.venue.split(",", 1)
        return parts[1].strip() if len(parts) > 1 else ""

    @property
    def directions_url(self) -> str | None:
        url = self.raw.get("Venue_Directions_URL", "").strip()
        verified = self.raw.get("Directions_Verified", "No").strip().lower() == "yes"
        return url if verified and url.startswith("https://") else None

    @property
    def titles(self) -> list[str]:
        return [t.strip() for t in self.raw.get("Guest_Titles", "").split(",") if t.strip()]


def event_info(settings: dict[str, str]) -> EventInfo:
    tz = _zone(settings.get("Event_Timezone", ""))
    start = datetime.combine(_parse_date(settings.get("Event_Date", "")), _parse_time(settings.get("Event_Time", ""))).replace(tzinfo=tz)
    try:
        age = int(settings.get("Birthday_Age", "17"))
    except ValueError:
        age = 17
    return EventInfo(
        celebrant_name=settings.get("Celebrant_Name", ""),
        age=age,
        title=settings.get("Event_Title", ""),
        subtitle=settings.get("Event_Subtitle", ""),
        start=start,
        timezone=str(tz.key),
        venue=settings.get("Venue", ""),
        dress_code=settings.get("Dress_Code", ""),
        rsvp_deadline=parse_aware(settings.get("RSVP_Deadline", ""), tz),
        link_expiry=parse_aware(settings.get("Invitation_Link_Expiry", ""), tz),
        published=settings.get("Publication_Status", "Draft").strip().lower() == "published",
        sample_approved=settings.get("Sample_Approved", "No").strip().lower() == "yes",
        raw=settings,
    )
