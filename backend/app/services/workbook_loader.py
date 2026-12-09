"""Parses Birthday_Management.xlsx back into in-memory records.

Columns are located by header name, so manual column re-ordering in Excel does
not break loading. Formula columns (e.g. Confirmed_Attendees) are ignored
because Python is the authoritative calculator.
"""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import load_workbook

from app.core import constants as C
from app.services.models import AdminMeta, Data, Guest, LogEntry, RsvpEntry, WishItem
from app.utils.text import clean_text, from_local_naive


class WorkbookFormatError(Exception):
    pass


REQUIRED_SHEETS = (C.SHEET_GUESTS, C.SHEET_SETTINGS)


def _s(value, max_length: int = 2000, multiline: bool = False) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return clean_text(value, max_length, multiline=multiline)


def _b(value, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"yes", "y", "true", "1", "oui"}


def _i(value, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _f(value) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _choice(value, allowed: tuple[str, ...], default: str) -> str:
    text = _s(value, 50)
    for option in allowed:
        if text.lower() == option.lower():
            return option
    return default


def _rows(ws, required_header: str) -> list[dict]:
    header_row = None
    headers: list[str] = []
    for r in range(1, min(ws.max_row, 10) + 1):
        values = [ws.cell(row=r, column=c).value for c in range(1, ws.max_column + 1)]
        if required_header in values:
            header_row = r
            headers = [str(v).strip() if v is not None else "" for v in values]
            break
    if header_row is None:
        raise WorkbookFormatError(f"Sheet {ws.title} is missing the {required_header} header")
    out = []
    for row in ws.iter_rows(min_row=header_row + 1, max_col=len(headers), values_only=True):
        record = {headers[i]: row[i] for i in range(len(headers)) if headers[i]}
        out.append(record)
    return out


def parse_workbook(path: Path, workbook_tz: str) -> Data:
    try:
        wb = load_workbook(path, data_only=False)
    except Exception as exc:  # noqa: BLE001 - any parse failure means a corrupt file
        raise WorkbookFormatError(f"Workbook could not be opened: {type(exc).__name__}") from exc

    for name in REQUIRED_SHEETS:
        if name not in wb.sheetnames:
            raise WorkbookFormatError(f"Missing worksheet {name}")

    data = Data(guests=[], history=[], wishlist=[], settings=dict(C.SETTINGS_DEFAULTS), logs=[], admins=[])
    tz = workbook_tz

    def dt(value):
        return from_local_naive(value, tz)

    # Settings ------------------------------------------------------------------
    for rec in _rows(wb[C.SHEET_SETTINGS], "Setting_Key"):
        key = _s(rec.get("Setting_Key"), 100)
        if not key:
            continue
        data.settings[key] = _s(rec.get("Setting_Value"), 4000, multiline=True)

    # Guests ----------------------------------------------------------------------
    seen_ids: set[str] = set()
    for rec in _rows(wb[C.SHEET_GUESTS], "Guest_ID"):
        gid = _s(rec.get("Guest_ID"), 20)
        if not gid:
            continue
        if gid in seen_ids:
            raise WorkbookFormatError(f"Duplicate Guest_ID {gid}")
        seen_ids.add(gid)
        allowed = _b(rec.get("Plus_One_Allowed"))
        rsvp = _choice(rec.get("RSVP_Status"), C.RSVP_VALUES, C.RSVP_PENDING)
        plus = _choice(rec.get("Plus_One_Status"), C.PLUS_VALUES, C.PLUS_PENDING if allowed else C.PLUS_NA)
        if not allowed:
            plus = C.PLUS_NA
        elif plus == C.PLUS_NA:
            plus = C.PLUS_PENDING
        data.guests.append(
            Guest(
                guest_id=gid,
                title=_s(rec.get("Title"), 20),
                full_name=_s(rec.get("Full_Name"), 120),
                phone_number=_s(rec.get("Phone_Number"), 20),
                plus_one_allowed=allowed,
                token_hash=_s(rec.get("Invitation_Token_Hash"), 128),
                link_encrypted=_s(rec.get("Invitation_Link_Encrypted"), 1000),
                invitation_status=_choice(rec.get("Invitation_Status"), C.INVITATION_VALUES, C.INV_NOT_SENT),
                invitation_sent_at=dt(rec.get("Invitation_Sent_At")),
                rsvp_status=rsvp,
                plus_one_status=plus,
                plus_one_name=_s(rec.get("Plus_One_Name"), 120),
                first_opened_at=dt(rec.get("First_Opened_At")),
                last_opened_at=dt(rec.get("Last_Opened_At")),
                open_count=max(0, _i(rec.get("Open_Count"))),
                rsvp_submitted_at=dt(rec.get("RSVP_Submitted_At")),
                last_updated_at=dt(rec.get("Last_Updated_At")),
                admin_notes=_s(rec.get("Admin_Notes"), 1000, multiline=True),
                is_active=_b(rec.get("Is_Active"), True),
                is_test=_b(rec.get("Is_Test"), False),
            )
        )

    # History -----------------------------------------------------------------------
    if C.SHEET_HISTORY in wb.sheetnames:
        for rec in _rows(wb[C.SHEET_HISTORY], "Response_ID"):
            rid = _s(rec.get("Response_ID"), 20)
            if not rid:
                continue
            d = rec.get("Response_Date")
            t = rec.get("Response_Time")
            if isinstance(d, datetime):
                d = d.date()
            if isinstance(t, datetime):
                t = t.time()
            if isinstance(d, date) and isinstance(t, time):
                stamp = datetime.combine(d, t).replace(tzinfo=ZoneInfo(tz)).astimezone(timezone.utc)
            elif isinstance(d, date):
                stamp = datetime.combine(d, time()).replace(tzinfo=ZoneInfo(tz)).astimezone(timezone.utc)
            else:
                stamp = datetime.now(timezone.utc)
            data.history.append(
                RsvpEntry(
                    response_id=rid,
                    guest_id=_s(rec.get("Guest_ID"), 20),
                    guest_name=_s(rec.get("Guest_Name"), 160),
                    previous_rsvp=_s(rec.get("Previous_RSVP"), 20),
                    new_rsvp=_s(rec.get("New_RSVP"), 20),
                    previous_plus_one=_s(rec.get("Previous_Plus_One_Status"), 20),
                    new_plus_one=_s(rec.get("New_Plus_One_Status"), 20),
                    timestamp=stamp,
                    source=_s(rec.get("Submission_Source"), 40),
                    request_id=_s(rec.get("Request_ID"), 64),
                )
            )

    # Wishlist --------------------------------------------------------------------
    if C.SHEET_WISHLIST in wb.sheetnames:
        for rec in _rows(wb[C.SHEET_WISHLIST], "Item_ID"):
            iid = _s(rec.get("Item_ID"), 20)
            if not iid:
                continue
            data.wishlist.append(
                WishItem(
                    item_id=iid,
                    name=_s(rec.get("Item_Name"), 120),
                    category=_s(rec.get("Category"), 40) or "Other",
                    description=_s(rec.get("Description"), 600, multiline=True),
                    estimated_price=_f(rec.get("Estimated_Price")),
                    currency=_s(rec.get("Currency"), 8) or "XAF",
                    image_url=_s(rec.get("Image_URL"), 2000),
                    purchase_url=_s(rec.get("Purchase_URL"), 2000),
                    priority=_choice(rec.get("Priority"), C.WISH_PRIORITIES, "Medium"),
                    display_order=_i(rec.get("Display_Order")),
                    availability=_choice(rec.get("Availability"), C.WISH_AVAILABILITY, "Available"),
                    is_visible=_b(rec.get("Is_Visible"), True),
                    created_at=dt(rec.get("Created_At")),
                    updated_at=dt(rec.get("Updated_At")),
                )
            )

    # Logs -------------------------------------------------------------------------
    if C.SHEET_LOGS in wb.sheetnames:
        for rec in _rows(wb[C.SHEET_LOGS], "Log_ID"):
            lid = _s(rec.get("Log_ID"), 20)
            if not lid:
                continue
            data.logs.append(
                LogEntry(
                    log_id=lid,
                    timestamp=dt(rec.get("Timestamp")) or datetime.now(timezone.utc),
                    action=_s(rec.get("Action"), 80),
                    guest_id=_s(rec.get("Guest_ID"), 20),
                    description=_s(rec.get("Description"), 500),
                    performed_by=_s(rec.get("Performed_By"), 60),
                    result=_s(rec.get("Result"), 20) or "Success",
                )
            )

    # Administrators --------------------------------------------------------------
    if C.SHEET_ADMINS in wb.sheetnames:
        for rec in _rows(wb[C.SHEET_ADMINS], "Admin_ID"):
            aid = _s(rec.get("Admin_ID"), 20)
            if not aid:
                continue
            data.admins.append(
                AdminMeta(
                    admin_id=aid,
                    display_name=_s(rec.get("Display_Name"), 80),
                    username=_s(rec.get("Username"), 60),
                    role=_choice(rec.get("Role"), C.ADMIN_ROLES, "Administrator"),
                    account_status=_choice(rec.get("Account_Status"), C.ADMIN_STATUSES, "Active"),
                    created_at=dt(rec.get("Created_At")),
                    last_login_at=dt(rec.get("Last_Login_At")),
                )
            )
    wb.close()
    return data
