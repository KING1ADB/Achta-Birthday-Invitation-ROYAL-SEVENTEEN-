"""Bulk guest list import (Excel .xlsx and CSV) with preview and validation."""

from __future__ import annotations

import csv
import io
import zipfile
from typing import Any

from openpyxl import load_workbook

from app.core import constants as C
from app.core.errors import AppError
from app.schemas.requests import GuestCreate, ImportCommit
from app.services.domain import EventService
from app.services.event import event_info
from app.services.models import Data
from app.utils.text import PhoneError, clean_text, normalize_phone, split_plus_one_marker

MAX_IMPORT_ROWS = 2000

# Canonical header aliases (lowercase, stripped of underscores/spaces)
_HEADER_ALIASES: dict[str, str] = {
    "title": "title",
    "civility": "title",
    "civilite": "title",
    "civilité": "title",
    "salutation": "title",
    "prefix": "title",
    "fullname": "full_name",
    "name": "full_name",
    "guestname": "full_name",
    "nom": "full_name",
    "nomcomplet": "full_name",
    "phonenumber": "phone_number",
    "phone": "phone_number",
    "telephone": "phone_number",
    "téléphone": "phone_number",
    "mobile": "phone_number",
    "whatsapp": "phone_number",
    "plusoneallowed": "plus_one_allowed",
    "plusone": "plus_one_allowed",
    "+1": "plus_one_allowed",
    "additionalguest": "plus_one_allowed",
    "accompagnant": "plus_one_allowed",
}

_TRUTHY = {"yes", "y", "true", "1", "oui", "+1"}
_FALSY = {"no", "n", "false", "0", "non", ""}


def _norm_header(raw: Any) -> str:
    if raw is None:
        return ""
    return "".join(ch for ch in str(raw).strip().lower() if ch.isalnum() or ch == "+")


def _parse_bool_cell(raw: Any) -> tuple[bool, bool]:
    """Return (value, is_valid)."""
    if raw is None or raw == "":
        return False, True
    if isinstance(raw, bool):
        return raw, True
    if isinstance(raw, (int, float)) and raw in (0, 1):
        return bool(int(raw)), True
    text = str(raw).strip().lower()
    if text in _TRUTHY:
        return True, True
    if text in _FALSY:
        return False, True
    return False, False


def _read_xlsx_rows(content: bytes) -> list[dict[str, Any]]:
    try:
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (zipfile.BadZipFile, Exception) as exc:
        raise AppError(422, "invalid_file", "The uploaded Excel file could not be read.") from exc

    try:
        ws = wb.active
        header_map: dict[int, str] = {}
        rows_out: list[dict[str, Any]] = []
        for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
            if idx > MAX_IMPORT_ROWS + 20:
                raise AppError(422, "too_many_rows", f"Import files are limited to {MAX_IMPORT_ROWS} rows.")
            if not header_map:
                candidate: dict[int, str] = {}
                for c_idx, cell in enumerate(row):
                    mapped = _HEADER_ALIASES.get(_norm_header(cell))
                    if mapped and mapped not in candidate.values():
                        candidate[c_idx] = mapped
                if "full_name" in candidate.values():
                    header_map = candidate
                continue
            if all(v is None or str(v).strip() == "" for v in row):
                continue
            record = {field: (row[c_idx] if c_idx < len(row) else None) for c_idx, field in header_map.items()}
            record["_row"] = idx
            rows_out.append(record)
        if not header_map:
            raise AppError(
                422,
                "missing_headers",
                "Could not find a 'Full Name' (or 'Name') column in the uploaded spreadsheet.",
            )
        return rows_out
    finally:
        wb.close()


def _read_csv_rows(content: bytes) -> list[dict[str, Any]]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = content.decode("latin-1")
        except UnicodeDecodeError as exc:
            raise AppError(422, "invalid_file", "The CSV file encoding is not supported.") from exc

    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    reader = csv.reader(io.StringIO(text), dialect)
    header_map: dict[int, str] = {}
    rows_out: list[dict[str, Any]] = []
    for idx, row in enumerate(reader, start=1):
        if idx > MAX_IMPORT_ROWS + 20:
            raise AppError(422, "too_many_rows", f"Import files are limited to {MAX_IMPORT_ROWS} rows.")
        if not header_map:
            candidate: dict[int, str] = {}
            for c_idx, cell in enumerate(row):
                mapped = _HEADER_ALIASES.get(_norm_header(cell))
                if mapped and mapped not in candidate.values():
                    candidate[c_idx] = mapped
            if "full_name" in candidate.values():
                header_map = candidate
            continue
        if all(not cell.strip() for cell in row):
            continue
        record: dict[str, Any] = {field: (row[c_idx] if c_idx < len(row) else "") for c_idx, field in header_map.items()}
        record["_row"] = idx
        rows_out.append(record)
    if not header_map:
        raise AppError(
            422,
            "missing_headers",
            "Could not find a 'Full Name' (or 'Name') column in the uploaded CSV file.",
        )
    return rows_out


def preview_import(data: Data, filename: str, content: bytes) -> dict:
    lower = (filename or "").lower()
    if lower.endswith(".xlsx"):
        raw_rows = _read_xlsx_rows(content)
    elif lower.endswith(".csv"):
        raw_rows = _read_csv_rows(content)
    else:
        raise AppError(422, "unsupported_file", "Please upload an Excel (.xlsx) or CSV (.csv) file.")

    titles = event_info(data.settings).titles
    title_lookup = {t.lower(): t for t in titles}
    default_cc = data.settings.get("Default_Country_Code", "237")

    existing_names = {g.full_name.lower() for g in data.guests if g.is_active and not g.is_test}
    existing_phones = {g.phone_number for g in data.guests if g.is_active and not g.is_test and g.phone_number}
    seen_names: set[str] = set()
    seen_phones: set[str] = set()

    preview_rows: list[dict] = []
    valid_count = 0
    error_count = 0
    warning_count = 0

    for item in raw_rows:
        errors: list[str] = []
        warnings: list[str] = []

        raw_name = clean_text(item.get("full_name"), 200)
        clean_name, marker_detected = split_plus_one_marker(raw_name)
        if not clean_name:
            errors.append("Missing guest name.")

        raw_title = clean_text(item.get("title"), 40)
        resolved_title = ""
        if raw_title:
            if raw_title.lower() in title_lookup:
                resolved_title = title_lookup[raw_title.lower()]
            else:
                errors.append(f"Invalid title '{raw_title}'. Allowed: {', '.join(titles)}.")

        raw_phone = item.get("phone_number")
        resolved_phone = ""
        if raw_phone not in (None, ""):
            try:
                resolved_phone = normalize_phone(raw_phone, default_cc)
            except PhoneError as exc:
                errors.append(str(exc))

        plus_col_val, plus_col_ok = _parse_bool_cell(item.get("plus_one_allowed"))
        if not plus_col_ok:
            errors.append(f"Invalid Plus One value '{item.get('plus_one_allowed')}'. Use Yes or No.")
        plus_one_allowed = plus_col_val or marker_detected
        if marker_detected:
            warnings.append("Detected (+1) in name and enabled plus-one permission.")

        # Duplicate detection (warnings only — never auto-merged)
        if clean_name:
            key = clean_name.lower()
            if key in existing_names:
                warnings.append("A guest with this exact name already exists in the workbook (not auto-merged).")
            elif key in seen_names:
                warnings.append("Duplicate name within this import file (not auto-merged).")
            seen_names.add(key)

        if resolved_phone:
            if resolved_phone in existing_phones:
                warnings.append("This phone number already exists in the workbook.")
            elif resolved_phone in seen_phones:
                warnings.append("Duplicate phone number within this import file.")
            seen_phones.add(resolved_phone)

        if errors:
            error_count += 1
        else:
            valid_count += 1
        if warnings:
            warning_count += 1

        preview_rows.append(
            {
                "row_number": item["_row"],
                "title": resolved_title or raw_title,
                "full_name": clean_name,
                "phone_number": resolved_phone or clean_text(raw_phone, 40),
                "plus_one_allowed": plus_one_allowed,
                "marker_detected": marker_detected,
                "errors": errors,
                "warnings": warnings,
                "include": len(errors) == 0,
            }
        )

    return {
        "total_rows": len(preview_rows),
        "valid_rows": valid_count,
        "error_rows": error_count,
        "warning_rows": warning_count,
        "sample_approved": event_info(data.settings).sample_approved,
        "rows": preview_rows,
    }


def commit_import(service: EventService, body: ImportCommit, admin: str) -> dict:
    selected = [r for r in body.rows if r.include]
    if not selected:
        raise AppError(422, "no_rows", "Select at least one valid guest row to import.")

    with service.store.transaction() as data:
        info = event_info(data.settings)
        if body.generate_links and not info.sample_approved:
            raise AppError(
                409,
                "sample_not_approved",
                "Review and approve the sample invitation before generating production invitation links.",
            )
        created_ids: list[str] = []
        for row in selected:
            guest = service._new_guest(
                data,
                GuestCreate(
                    title=row.title,
                    full_name=row.full_name,
                    phone_number=row.phone_number,
                    plus_one_allowed=row.plus_one_allowed,
                    is_test=False,
                ),
            )
            data.guests.append(guest)
            if body.generate_links:
                service._generate_link_locked(data, guest, admin)
            created_ids.append(guest.guest_id)
        service.store.add_log(
            data,
            "Bulk Guest Import",
            "",
            f"Imported {len(created_ids)} guest(s)" + (" with invitation links" if body.generate_links else ""),
            admin,
        )
    return {"imported": len(created_ids), "guest_ids": created_ids}
