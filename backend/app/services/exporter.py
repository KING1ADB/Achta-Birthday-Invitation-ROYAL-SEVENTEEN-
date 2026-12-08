"""Excel report & template exports (with optional LibreOffice recalculation)."""

from __future__ import annotations

import io
import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from app.core import constants as C
from app.services.domain import EventService
from app.services.models import Data, Guest
from app.services.stats import guest_attendees
from app.services.workbook_builder import HEADER_FILL, HEADER_FONT, ROYAL, SILVER_BORDER, SILVER_FILL, put
from app.utils.text import to_local_naive

log = logging.getLogger("royal.export")


def recalculate_xlsx_if_supported(raw_bytes: bytes, libreoffice_path: str | None = None) -> bytes:
    """If LibreOffice is available, evaluate formula caches so downloaded files open with cached values."""
    exe = libreoffice_path or shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return raw_bytes
    try:
        with tempfile.TemporaryDirectory(prefix="rs_calc_") as tmpdir:
            src = Path(tmpdir) / "input.xlsx"
            out_dir = Path(tmpdir) / "out"
            out_dir.mkdir()
            src.write_bytes(raw_bytes)
            proc = subprocess.run(
                [exe, "--headless", "--convert-to", "xlsx", "--outdir", str(out_dir), str(src)],
                capture_output=True,
                timeout=30,
                check=False,
            )
            out_file = out_dir / "input.xlsx"
            if proc.returncode == 0 and out_file.is_file():
                return out_file.read_bytes()
    except Exception:  # noqa: BLE001
        log.warning("LibreOffice recalculation skipped due to an error", exc_info=True)
    return raw_bytes


def _styled_sheet(title: str, headers: list[str], rows: list[list], widths: list[int]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    for col_idx, name in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = SILVER_BORDER
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"

    for r_idx, values in enumerate(rows, start=2):
        for c_idx, val in enumerate(values, start=1):
            cell = put(ws, r_idx, c_idx, val)
            cell.border = SILVER_BORDER
            if r_idx % 2 == 1:
                cell.fill = SILVER_FILL
    for idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_attendees_report(data: Data, tz: str) -> bytes:
    confirmed = [g for g in data.guests if g.is_active and not g.is_test and g.rsvp_status == C.RSVP_CONFIRMED]
    headers = [
        "Guest ID",
        "Title",
        "Full Name",
        "Phone Number",
        "Plus-One Allowed",
        "Plus-One Status",
        "Plus-One Name",
        "Confirmed Attendees",
        "RSVP Submitted At",
        "Notes",
    ]
    rows = [
        [
            g.guest_id,
            g.title,
            g.full_name,
            g.phone_number,
            C.YES if g.plus_one_allowed else C.NO,
            g.plus_one_status,
            g.plus_one_name,
            guest_attendees(g),
            to_local_naive(g.rsvp_submitted_at, tz).strftime("%Y-%m-%d %H:%M") if g.rsvp_submitted_at else "",
            g.admin_notes,
        ]
        for g in confirmed
    ]
    return _styled_sheet("Confirmed_Attendees", headers, rows, [11, 10, 26, 18, 16, 16, 22, 18, 18, 28])


def export_status_report(data: Data, status: str, title: str, tz: str) -> bytes:
    matching = [g for g in data.guests if g.is_active and not g.is_test and g.rsvp_status == status]
    headers = [
        "Guest ID",
        "Title",
        "Full Name",
        "Phone Number",
        "Invitation Status",
        "Invitation Sent At",
        "Open Count",
        "Last Updated",
        "Notes",
    ]
    rows = [
        [
            g.guest_id,
            g.title,
            g.full_name,
            g.phone_number,
            g.invitation_status,
            to_local_naive(g.invitation_sent_at, tz).strftime("%Y-%m-%d %H:%M") if g.invitation_sent_at else "",
            g.open_count,
            to_local_naive(g.last_updated_at, tz).strftime("%Y-%m-%d %H:%M") if g.last_updated_at else "",
            g.admin_notes,
        ]
        for g in matching
    ]
    return _styled_sheet(title, headers, rows, [11, 10, 26, 18, 16, 18, 12, 18, 28])


def export_invitation_links(service: EventService) -> bytes:
    with service.store.view() as data:
        guests: list[Guest] = [g for g in data.guests if g.is_active and not g.is_test]
        headers = [
            "Guest ID",
            "Title",
            "Full Name",
            "Display Name",
            "Phone Number",
            "Plus-One Allowed",
            "Invitation Status",
            "Personalised Invitation Link",
            "WhatsApp Message",
        ]
        rows = []
        for g in guests:
            link = service.link_for_guest(g) or ""
            msg = service.whatsapp_message(data, g, link) if link else ""
            rows.append(
                [
                    g.guest_id,
                    g.title,
                    g.full_name,
                    g.display_name,
                    g.phone_number,
                    C.YES if g.plus_one_allowed else C.NO,
                    g.invitation_status,
                    link,
                    msg,
                ]
            )
    return _styled_sheet("Invitation_Links", headers, rows, [11, 10, 24, 28, 18, 16, 16, 54, 64])


def export_import_template(titles: list[str]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Guest_List_Template"
    headers = ["Title", "Full Name", "Phone Number", "Plus One Allowed"]
    for idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=idx, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = SILVER_BORDER
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"

    examples = [
        ["Miss", "Amina Ndiaye (+1)", "+237 6 90 00 00 01", "Yes"],
        ["Mr", "Lucas Mbarga", "+237 6 70 00 00 02", "No"],
    ]
    hint_font = Font(italic=True, color="5A6275")
    for r_idx, row in enumerate(examples, start=2):
        for c_idx, val in enumerate(row, start=1):
            c = ws.cell(row=r_idx, column=c_idx, value=val)
            c.font = hint_font
            c.border = SILVER_BORDER

    dv_yn = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True)
    ws.add_data_validation(dv_yn)
    dv_yn.add("D2:D1000")
    if titles:
        formula = '"' + ",".join(titles) + '"'
        if len(formula) <= 255:
            dv_t = DataValidation(type="list", formula1=formula, allow_blank=True)
            ws.add_data_validation(dv_t)
            dv_t.add("A2:A1000")

    for idx, w in enumerate([12, 30, 22, 18], start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w

    notes = wb.create_sheet("Instructions")
    notes["A1"] = "Royal Seventeen — Guest List Import Template"
    notes["A1"].font = Font(bold=True, size=14, color=ROYAL)
    instructions = [
        "1. Replace the two italic example rows on the 'Guest_List_Template' sheet with your invited guests.",
        "2. Full Name is required. Adding (+1) at the end of a name automatically enables Plus One Allowed.",
        "3. Phone Number is optional; local Cameroon numbers automatically receive +237 when imported.",
        "4. Upload this .xlsx file (or a CSV with the same columns) in the Admin Dashboard > Import Guests.",
    ]
    for i, line in enumerate(instructions, start=3):
        notes.cell(row=i, column=1, value=line)
    notes.column_dimensions["A"].width = 96

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
