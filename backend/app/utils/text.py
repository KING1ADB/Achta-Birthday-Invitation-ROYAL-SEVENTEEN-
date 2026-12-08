"""Text, phone and time helpers."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")
FORMULA_TRIGGERS = ("=", "+", "-", "@", "\t", "\r", "\n", "\uff1d", "\uff0b", "\uff0d", "\uff20")
_PLUS_ONE_MARKER = re.compile(r"\s*[\(\[]\s*\+\s*1\s*[\)\]]\s*$")


def clean_text(value: object, max_length: int = 500, multiline: bool = False) -> str:
    """Normalise user supplied text: strip control chars, collapse whitespace, limit length."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = _CONTROL_CHARS.sub("", text)
    if multiline:
        text = "\n".join(_WHITESPACE.sub(" ", line).strip() for line in text.replace("\r\n", "\n").split("\n"))
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
    else:
        text = _WHITESPACE.sub(" ", text).strip()
    return text[:max_length]


def is_formula_like(text: str) -> bool:
    return bool(text) and text.startswith(FORMULA_TRIGGERS)


def csv_safe(value: object) -> object:
    """OWASP recommendation for CSV exports: prefix formula triggers with an apostrophe."""
    if isinstance(value, str) and is_formula_like(value):
        return "'" + value
    return value


def split_plus_one_marker(name: str) -> tuple[str, bool]:
    """Detect a trailing "(+1)" marker. Returns (name without marker, has_marker)."""
    cleaned = clean_text(name, 200)
    if _PLUS_ONE_MARKER.search(cleaned):
        return _PLUS_ONE_MARKER.sub("", cleaned).strip(), True
    return cleaned, False


class PhoneError(ValueError):
    pass


def normalize_phone(raw: object, default_country_code: str = "237") -> str:
    """Return an E.164-like phone number ("+237690000000") or "" when empty.

    Raises PhoneError for values that cannot be a valid phone number.
    """
    if raw is None:
        return ""
    if isinstance(raw, float) and raw.is_integer():
        raw = int(raw)
    text = clean_text(raw, 40)
    if not text:
        return ""
    compact = re.sub(r"[\s\-\.\(\)/]", "", text)
    if compact.startswith("00"):
        compact = "+" + compact[2:]
    if not re.fullmatch(r"\+?\d{6,15}", compact):
        raise PhoneError("Phone numbers may only contain digits, spaces and an optional leading +.")
    if compact.startswith("+"):
        digits = compact[1:]
    else:
        cc = re.sub(r"\D", "", default_country_code or "")
        if cc and compact.startswith(cc) and len(compact) > len(cc) + 7:
            digits = compact
        elif cc:
            digits = cc + compact.lstrip("0")
        else:
            digits = compact
    if not 8 <= len(digits) <= 15:
        raise PhoneError("Phone number length is not valid.")
    return "+" + digits


def whatsapp_digits(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_local_naive(dt: datetime, tz_name: str) -> datetime:
    """Convert an aware datetime to a naive datetime in the workbook timezone (Excel has no tz support)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ZoneInfo(tz_name)).replace(tzinfo=None, microsecond=0)


def from_local_naive(value: object, tz_name: str) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, date):
        dt = datetime.combine(value, time())
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip())
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ZoneInfo(tz_name))
    return dt.astimezone(timezone.utc)


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def format_event_date(d: date) -> str:
    return f"{d.strftime('%A')}, {d.day} {d.strftime('%B')} {d.year}"


def format_event_time(t: time) -> str:
    hour = t.hour % 12 or 12
    suffix = "AM" if t.hour < 12 else "PM"
    return f"{hour}:{t.minute:02d} {suffix}"
