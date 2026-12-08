"""Builds the styled Birthday_Management.xlsx workbook from the in-memory data.

The whole workbook is regenerated on every save. This guarantees that table
ranges always cover every row, formulas, validations, conditional formats and
charts are always present (openpyxl does not round-trip charts), and that no
stale structure survives.
"""

from __future__ import annotations

from datetime import datetime

from openpyxl import Workbook
from openpyxl.cell.cell import Cell
from openpyxl.chart import BarChart, DoughnutChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

from app.core import constants as C
from app.services.models import Data
from app.services.stats import Stats, compute_stats
from app.utils.text import is_formula_like, to_local_naive

ROYAL = "002366"
NAVY = "07162F"
SAPPHIRE = "0F52BA"
SILVER = "C0C0C0"
PLATINUM = "E7EBF2"
WHITE = "FFFFFF"
SOFT_BLUE = "D6E2F5"

HEADER_FILL = PatternFill("solid", start_color=ROYAL, end_color=ROYAL)
TITLE_FILL = PatternFill("solid", start_color=NAVY, end_color=NAVY)
SILVER_FILL = PatternFill("solid", start_color=PLATINUM, end_color=PLATINUM)
HEADER_FONT = Font(name="Calibri", bold=True, color=WHITE, size=11)
TITLE_FONT = Font(name="Georgia", bold=True, color=WHITE, size=18)
SUBTITLE_FONT = Font(name="Georgia", italic=True, color=SILVER, size=11)
SILVER_SIDE = Side(style="thin", color=SILVER)
SILVER_BORDER = Border(left=SILVER_SIDE, right=SILVER_SIDE, top=SILVER_SIDE, bottom=SILVER_SIDE)
DT_FORMAT = "yyyy-mm-dd hh:mm"
VALIDATION_ROWS = 2000

TABLE_STYLE = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)

GUEST_TABLE = "Guests"


def _ref(col: str) -> str:
    """Structured reference to the current row of the Guests table (file-format form of [@Col])."""
    return f"{GUEST_TABLE}[[#This Row],[{col}]]"


ATTENDEES_ROW_FORMULA = (
    f'=IF(OR({_ref("Is_Active")}<>"Yes",{_ref("Is_Test")}="Yes"),0,'
    f'IF({_ref("RSVP_Status")}="Confirmed",1+IF(AND({_ref("Plus_One_Allowed")}="Yes",'
    f'{_ref("Plus_One_Status")}="Confirmed"),1,0),0))'
)

_REAL = 'Guests[Is_Active],"Yes",Guests[Is_Test],"No"'

# (label, formula, stats attribute, number format)
DASHBOARD_METRICS: tuple[tuple[str, str, str, str], ...] = (
    ("Total registered guests", f"=COUNTIFS({_REAL})", "total_registered", "0"),
    ("Total invitations sent", f'=COUNTIFS(Guests[Invitation_Status],"Sent",{_REAL})', "invitations_sent", "0"),
    ("Total invitations not yet sent", f'=COUNTIFS(Guests[Invitation_Status],"Not Sent",{_REAL})', "invitations_not_sent", "0"),
    ("Confirmed primary guests", f'=COUNTIFS(Guests[RSVP_Status],"Confirmed",{_REAL})', "confirmed", "0"),
    ("Declined primary guests", f'=COUNTIFS(Guests[RSVP_Status],"Declined",{_REAL})', "declined", "0"),
    ("Primary guests awaiting a response", f'=COUNTIFS(Guests[RSVP_Status],"Pending",{_REAL})', "pending", "0"),
    (
        "Sent invitations awaiting a response",
        f'=COUNTIFS(Guests[Invitation_Status],"Sent",Guests[RSVP_Status],"Pending",{_REAL})',
        "sent_awaiting",
        "0",
    ),
    ("Total permitted plus-ones", f'=COUNTIFS(Guests[Plus_One_Allowed],"Yes",{_REAL})', "plus_ones_permitted", "0"),
    (
        "Total confirmed plus-ones",
        f'=COUNTIFS(Guests[Plus_One_Allowed],"Yes",Guests[RSVP_Status],"Confirmed",Guests[Plus_One_Status],"Confirmed",{_REAL})',
        "plus_ones_confirmed",
        "0",
    ),
    (
        "Total declined plus-ones",
        f'=COUNTIFS(Guests[Plus_One_Allowed],"Yes",Guests[RSVP_Status],"Confirmed",Guests[Plus_One_Status],"Declined",{_REAL})',
        "plus_ones_declined",
        "0",
    ),
    (
        "Pending plus-ones (confirmed primary guests)",
        f'=COUNTIFS(Guests[Plus_One_Allowed],"Yes",Guests[RSVP_Status],"Confirmed",Guests[Plus_One_Status],"Pending",{_REAL})',
        "plus_ones_pending",
        "0",
    ),
    ("Total confirmed attendees", "=SUM(Guests[Confirmed_Attendees])", "total_attendees", "0"),
    (
        "RSVP response rate",
        '=IFERROR((COUNTIFS(Guests[Invitation_Status],"Sent",Guests[RSVP_Status],"Confirmed",'
        f'{_REAL})+COUNTIFS(Guests[Invitation_Status],"Sent",Guests[RSVP_Status],"Declined",{_REAL}))'
        f'/COUNTIFS(Guests[Invitation_Status],"Sent",{_REAL}),0)',
        "response_rate",
        "0.0%",
    ),
    (
        "Attendance confirmation rate",
        f'=IFERROR(COUNTIFS(Guests[RSVP_Status],"Confirmed",{_REAL})/COUNTIFS({_REAL}),0)',
        "confirmation_rate",
        "0.0%",
    ),
)
DASHBOARD_FIRST_ROW = 6
METRIC_ROW = {attr: DASHBOARD_FIRST_ROW + i for i, (_, _, attr, _) in enumerate(DASHBOARD_METRICS)}


# ---------------------------------------------------------------------------------
# Low level helpers
# ---------------------------------------------------------------------------------
def put(ws, row: int, col: int, value) -> Cell:
    """Write a value; user-supplied strings can never become formulas (formula-injection safe)."""
    cell = ws.cell(row=row, column=col)
    if isinstance(value, str):
        cell.value = value
        if cell.data_type == "f" or is_formula_like(value):
            cell.data_type = "s"
            cell.quotePrefix = True
    else:
        cell.value = value
    return cell


def put_formula(ws, row: int, col: int, formula: str) -> Cell:
    cell = ws.cell(row=row, column=col)
    cell.value = formula
    return cell


def yn(flag: bool) -> str:
    return C.YES if flag else C.NO


def _style_header(ws, columns: tuple[str, ...], row: int = 1) -> None:
    for idx, name in enumerate(columns, start=1):
        cell = ws.cell(row=row, column=idx, value=name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = SILVER_BORDER
    ws.row_dimensions[row].height = 30
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def _add_table(ws, name: str, columns: tuple[str, ...], n_rows: int) -> None:
    last_row = max(2, n_rows + 1)  # a table needs at least one data row
    ref = f"A1:{get_column_letter(len(columns))}{last_row}"
    table = Table(displayName=name, ref=ref)
    table.tableStyleInfo = TABLE_STYLE
    ws.add_table(table)


def _widths(ws, widths: dict[str, float]) -> None:
    for letter, width in widths.items():
        ws.column_dimensions[letter].width = width


def _col(columns: tuple[str, ...], name: str) -> str:
    return get_column_letter(columns.index(name) + 1)


def _list_validation(ws, values: list[str] | tuple[str, ...], cell_range: str, prompt: str | None = None) -> None:
    formula = '"' + ",".join(values) + '"'
    if len(formula) > 255:  # Excel limit for inline lists
        return
    dv = DataValidation(type="list", formula1=formula, allow_blank=True, showErrorMessage=True)
    dv.error = "Please choose a value from the list."
    dv.errorTitle = "Invalid value"
    if prompt:
        dv.prompt = prompt
        dv.showInputMessage = True
    ws.add_data_validation(dv)
    dv.add(cell_range)


def _dt(value: datetime | None, tz: str):
    return to_local_naive(value, tz) if value else None


# ---------------------------------------------------------------------------------
# Sheets
# ---------------------------------------------------------------------------------
def _build_guests(ws, data: Data, tz: str) -> None:
    cols = C.GUEST_COLUMNS
    _style_header(ws, cols)
    titles = [t.strip() for t in data.settings.get("Guest_Titles", "").split(",") if t.strip()]
    for r, g in enumerate(data.guests, start=2):
        values = [
            g.guest_id,
            g.title,
            g.full_name,
            g.display_name,
            g.phone_number,
            yn(g.plus_one_allowed),
            g.token_hash,
            g.link_encrypted,
            g.invitation_status,
            _dt(g.invitation_sent_at, tz),
            g.rsvp_status,
            g.plus_one_status,
            g.plus_one_name,
            None,  # Confirmed_Attendees -> formula
            _dt(g.first_opened_at, tz),
            _dt(g.last_opened_at, tz),
            g.open_count,
            _dt(g.rsvp_submitted_at, tz),
            _dt(g.last_updated_at, tz),
            g.admin_notes,
            yn(g.is_active),
            yn(g.is_test),
        ]
        for c, value in enumerate(values, start=1):
            put(ws, r, c, value)
        put_formula(ws, r, cols.index("Confirmed_Attendees") + 1, ATTENDEES_ROW_FORMULA)
        for name in ("Invitation_Sent_At", "First_Opened_At", "Last_Opened_At", "RSVP_Submitted_At", "Last_Updated_At"):
            ws.cell(row=r, column=cols.index(name) + 1).number_format = DT_FORMAT
    if not data.guests:
        put_formula(ws, 2, cols.index("Confirmed_Attendees") + 1, ATTENDEES_ROW_FORMULA)
    _add_table(ws, GUEST_TABLE, cols, len(data.guests))

    end = VALIDATION_ROWS
    _list_validation(ws, C.RSVP_VALUES, f"{_col(cols, 'RSVP_Status')}2:{_col(cols, 'RSVP_Status')}{end}")
    _list_validation(ws, C.PLUS_VALUES, f"{_col(cols, 'Plus_One_Status')}2:{_col(cols, 'Plus_One_Status')}{end}")
    _list_validation(ws, C.INVITATION_VALUES, f"{_col(cols, 'Invitation_Status')}2:{_col(cols, 'Invitation_Status')}{end}")
    for name in ("Plus_One_Allowed", "Is_Active", "Is_Test"):
        _list_validation(ws, (C.YES, C.NO), f"{_col(cols, name)}2:{_col(cols, name)}{end}")
    if titles:
        _list_validation(ws, titles, f"{_col(cols, 'Title')}2:{_col(cols, 'Title')}{end}")
    count_dv = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    ws.add_data_validation(count_dv)
    count_dv.add(f"{_col(cols, 'Open_Count')}2:{_col(cols, 'Open_Count')}{end}")

    rsvp = _col(cols, "RSVP_Status")
    rng = f"{rsvp}2:{rsvp}{end}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Confirmed"'], fill=PatternFill("solid", start_color=SOFT_BLUE, end_color=SOFT_BLUE), font=Font(color=ROYAL, bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Declined"'], fill=PatternFill("solid", start_color="E4E4E4", end_color="E4E4E4"), font=Font(color="5A5A5A")))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Pending"'], fill=PatternFill("solid", start_color="FFF7E0", end_color="FFF7E0"), font=Font(color="7A5B00")))
    plus = _col(cols, "Plus_One_Status")
    ws.conditional_formatting.add(f"{plus}2:{plus}{end}", CellIsRule(operator="equal", formula=['"Confirmed"'], fill=PatternFill("solid", start_color=SOFT_BLUE, end_color=SOFT_BLUE), font=Font(color=ROYAL, bold=True)))
    inv = _col(cols, "Invitation_Status")
    ws.conditional_formatting.add(f"{inv}2:{inv}{end}", CellIsRule(operator="equal", formula=['"Sent"'], font=Font(color=SAPPHIRE, bold=True)))
    test = _col(cols, "Is_Test")
    ws.conditional_formatting.add(
        f"A2:{get_column_letter(len(cols))}{end}",
        FormulaRule(formula=[f'${test}2="Yes"'], font=Font(color="8A8FA3", italic=True)),
    )

    _widths(ws, {"A": 10, "B": 8, "C": 26, "D": 30, "E": 17, "F": 11, "G": 14, "H": 14, "I": 12, "J": 17, "K": 12,
                 "L": 15, "M": 22, "N": 12, "O": 17, "P": 17, "Q": 9, "R": 17, "S": 17, "T": 28, "U": 9, "V": 9})
    grey = Font(color="8A8FA3", size=9)
    for r in range(2, len(data.guests) + 2):
        ws.cell(row=r, column=7).font = grey
        ws.cell(row=r, column=8).font = grey


def _build_history(ws, data: Data, tz: str) -> None:
    cols = C.HISTORY_COLUMNS
    _style_header(ws, cols)
    for r, h in enumerate(data.history, start=2):
        local = to_local_naive(h.timestamp, tz)
        values = [h.response_id, h.guest_id, h.guest_name, h.previous_rsvp, h.new_rsvp, h.previous_plus_one,
                  h.new_plus_one, local.date(), local.time(), h.source, h.request_id]
        for c, value in enumerate(values, start=1):
            put(ws, r, c, value)
        ws.cell(row=r, column=8).number_format = "yyyy-mm-dd"
        ws.cell(row=r, column=9).number_format = "hh:mm:ss"
    _add_table(ws, "RSVPHistory", cols, len(data.history))
    _widths(ws, {"A": 12, "B": 10, "C": 28, "D": 14, "E": 14, "F": 22, "G": 22, "H": 13, "I": 11, "J": 18, "K": 38})
    new = _col(cols, "New_RSVP")
    ws.conditional_formatting.add(f"{new}2:{new}{VALIDATION_ROWS}", CellIsRule(operator="equal", formula=['"Confirmed"'], font=Font(color=ROYAL, bold=True)))


def _build_wishlist(ws, data: Data, tz: str) -> None:
    cols = C.WISHLIST_COLUMNS
    _style_header(ws, cols)
    items = sorted(data.wishlist, key=lambda w: (w.display_order, w.item_id))
    for r, w in enumerate(items, start=2):
        values = [w.item_id, w.name, w.category, w.description, w.estimated_price, w.currency, w.image_url,
                  w.purchase_url, w.priority, w.display_order, w.availability, yn(w.is_visible),
                  _dt(w.created_at, tz), _dt(w.updated_at, tz)]
        for c, value in enumerate(values, start=1):
            put(ws, r, c, value)
        ws.cell(row=r, column=5).number_format = "#,##0.00"
        ws.cell(row=r, column=13).number_format = DT_FORMAT
        ws.cell(row=r, column=14).number_format = DT_FORMAT
    _add_table(ws, "Wishlist", cols, len(items))
    end = VALIDATION_ROWS
    _list_validation(ws, C.WISH_PRIORITIES, f"{_col(cols, 'Priority')}2:{_col(cols, 'Priority')}{end}")
    _list_validation(ws, C.WISH_AVAILABILITY, f"{_col(cols, 'Availability')}2:{_col(cols, 'Availability')}{end}")
    _list_validation(ws, (C.YES, C.NO), f"{_col(cols, 'Is_Visible')}2:{_col(cols, 'Is_Visible')}{end}")
    price_dv = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True)
    ws.add_data_validation(price_dv)
    price_dv.add(f"E2:E{end}")
    _widths(ws, {"A": 9, "B": 28, "C": 14, "D": 40, "E": 14, "F": 9, "G": 30, "H": 30, "I": 10, "J": 13, "K": 13, "L": 10, "M": 17, "N": 17})


def _build_settings(ws, data: Data) -> None:
    cols = C.SETTINGS_COLUMNS
    _style_header(ws, cols)
    keys = list(C.SETTINGS_DEFAULTS.keys()) + [k for k in data.settings if k not in C.SETTINGS_DEFAULTS]
    for r, key in enumerate(keys, start=2):
        put(ws, r, 1, key)
        put(ws, r, 2, data.settings.get(key, C.SETTINGS_DEFAULTS.get(key, "")))
        put(ws, r, 3, C.SETTINGS_DESCRIPTIONS.get(key, ""))
        ws.cell(row=r, column=1).font = Font(bold=True, color=ROYAL)
        ws.cell(row=r, column=2).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=r, column=3).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=r, column=3).font = Font(italic=True, color="5A6275", size=9)
    _add_table(ws, "EventSettings", cols, len(keys))
    _widths(ws, {"A": 30, "B": 70, "C": 60})


def _build_logs(ws, data: Data, tz: str) -> None:
    cols = C.LOG_COLUMNS
    _style_header(ws, cols)
    for r, entry in enumerate(data.logs, start=2):
        values = [entry.log_id, to_local_naive(entry.timestamp, tz), entry.action, entry.guest_id,
                  entry.description, entry.performed_by, entry.result]
        for c, value in enumerate(values, start=1):
            put(ws, r, c, value)
        ws.cell(row=r, column=2).number_format = "yyyy-mm-dd hh:mm:ss"
    _add_table(ws, "ActivityLogs", cols, len(data.logs))
    _widths(ws, {"A": 11, "B": 20, "C": 26, "D": 10, "E": 70, "F": 16, "G": 10})
    res = _col(cols, "Result")
    ws.conditional_formatting.add(f"{res}2:{res}{max(VALIDATION_ROWS, len(data.logs) + 10)}", CellIsRule(operator="notEqual", formula=['"Success"'], font=Font(color="A61B1B", bold=True)))


def _build_admins(ws, data: Data, tz: str) -> None:
    cols = C.ADMIN_COLUMNS
    _style_header(ws, cols)
    for r, a in enumerate(data.admins, start=2):
        values = [a.admin_id, a.display_name, a.username, a.role, a.account_status, _dt(a.created_at, tz), _dt(a.last_login_at, tz)]
        for c, value in enumerate(values, start=1):
            put(ws, r, c, value)
        ws.cell(row=r, column=6).number_format = DT_FORMAT
        ws.cell(row=r, column=7).number_format = DT_FORMAT
    _add_table(ws, "Administrators", cols, len(data.admins))
    _list_validation(ws, C.ADMIN_ROLES, f"D2:D{VALIDATION_ROWS}")
    _list_validation(ws, C.ADMIN_STATUSES, f"E2:E{VALIDATION_ROWS}")
    _widths(ws, {"A": 10, "B": 24, "C": 20, "D": 15, "E": 15, "F": 18, "G": 18})


def _build_dashboard(ws, data: Data, stats: Stats, saved_at_local: datetime) -> None:
    ws.sheet_view.showGridLines = False
    title = data.settings.get("Event_Title", "Royal Seventeen")
    ws.merge_cells("A1:H1")
    ws.merge_cells("A2:H2")
    ws["A1"].value = f"{title} \u2014 Attendance Dashboard"
    ws["A2"].value = data.settings.get("Event_Subtitle", "") + "  \u2022  All figures exclude inactive and test invitations"
    for row in (1, 2):
        for col in range(1, 9):
            ws.cell(row=row, column=col).fill = TITLE_FILL
    ws["A1"].font = TITLE_FONT
    ws["A2"].font = SUBTITLE_FONT
    ws["A1"].alignment = Alignment(vertical="center", indent=1)
    ws["A2"].alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 36
    ws.row_dimensions[2].height = 22

    ws["A4"].value = "Last updated"
    ws["A4"].font = Font(bold=True, color=ROYAL)
    ws["B4"].value = '=IF(COUNT(Guests[Last_Updated_At])=0,"",MAX(Guests[Last_Updated_At]))'
    ws["B4"].number_format = DT_FORMAT
    ws["B4"].alignment = Alignment(horizontal="left")
    ws["C4"].value = saved_at_local
    ws["C4"].number_format = DT_FORMAT
    ws["C4"].alignment = Alignment(horizontal="left")
    ws["D4"].value = "\u2190 workbook saved by server"
    ws["D4"].font = Font(italic=True, color="5A6275", size=9)

    headers = ("Metric", "Live value (Excel formula)", "Server value at save", "Check")
    for idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=5, column=idx, value=text)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = SILVER_BORDER
    ws.row_dimensions[5].height = 32

    for i, (label, formula, attr, fmt) in enumerate(DASHBOARD_METRICS):
        r = DASHBOARD_FIRST_ROW + i
        label_cell = ws.cell(row=r, column=1, value=label)
        live = ws.cell(row=r, column=2, value=formula)
        snap = ws.cell(row=r, column=3, value=getattr(stats, attr))
        if fmt.endswith("%"):
            check = f'=IF(ROUND(B{r},4)=ROUND(C{r},4),"\u2714 Match","\u26a0 Recalculate")'
        else:
            check = f'=IF(B{r}=C{r},"\u2714 Match","\u26a0 Recalculate")'
        chk = ws.cell(row=r, column=4, value=check)
        live.number_format = fmt
        snap.number_format = fmt
        fill = SILVER_FILL if i % 2 else PatternFill("solid", start_color=WHITE, end_color=WHITE)
        for cell in (label_cell, live, snap, chk):
            cell.border = SILVER_BORDER
            cell.fill = fill
        live.font = Font(bold=True, size=12, color=ROYAL)
        snap.font = Font(color="5A6275")
        chk.font = Font(color=SAPPHIRE, size=9)
        for cell in (live, snap, chk):
            cell.alignment = Alignment(horizontal="center")
        if attr == "total_attendees":
            label_cell.font = Font(bold=True, color=ROYAL)
            live.font = Font(bold=True, size=14, color=SAPPHIRE)

    # Chart source blocks (formulas pointing at the live values)
    ws["F5"].value = "RSVP status"
    ws["G5"].value = "Guests"
    ws["F6"].value = "Confirmed"
    ws["G6"].value = f"=B{METRIC_ROW['confirmed']}"
    ws["F7"].value = "Declined"
    ws["G7"].value = f"=B{METRIC_ROW['declined']}"
    ws["F8"].value = "Pending"
    ws["G8"].value = f"=B{METRIC_ROW['pending']}"

    ws["F11"].value = "Attendance"
    ws["G11"].value = "People"
    ws["F12"].value = "Primary guests"
    ws["G12"].value = f"=B{METRIC_ROW['confirmed']}"
    ws["F13"].value = "Plus-ones"
    ws["G13"].value = f"=B{METRIC_ROW['plus_ones_confirmed']}"
    ws["F14"].value = "Pending plus-ones"
    ws["G14"].value = f"=B{METRIC_ROW['plus_ones_pending']}"
    ws["F15"].value = "Total attendees"
    ws["G15"].value = f"=B{METRIC_ROW['total_attendees']}"
    for cell in ("F5", "G5", "F11", "G11"):
        ws[cell].fill = HEADER_FILL
        ws[cell].font = HEADER_FONT
        ws[cell].alignment = Alignment(horizontal="center")
    for r in list(range(6, 9)) + list(range(12, 16)):
        ws.cell(row=r, column=6).border = SILVER_BORDER
        ws.cell(row=r, column=7).border = SILVER_BORDER
        ws.cell(row=r, column=7).alignment = Alignment(horizontal="center")

    doughnut = DoughnutChart()
    doughnut.title = "RSVP distribution"
    doughnut.holeSize = 55
    doughnut.add_data(Reference(ws, min_col=7, min_row=5, max_row=8), titles_from_data=True)
    doughnut.set_categories(Reference(ws, min_col=6, min_row=6, max_row=8))
    series = doughnut.series[0]
    for idx, color in enumerate((ROYAL, SILVER, "8FB3E8")):
        point = DataPoint(idx=idx)
        point.graphicalProperties.solidFill = color
        point.graphicalProperties.line.solidFill = WHITE
        series.dPt.append(point)
    doughnut.dataLabels = DataLabelList()
    doughnut.dataLabels.showVal = True
    doughnut.height = 8
    doughnut.width = 12
    ws.add_chart(doughnut, "A22")

    bar = BarChart()
    bar.type = "col"
    bar.title = "Overall attendance"
    bar.add_data(Reference(ws, min_col=7, min_row=11, max_row=15), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=6, min_row=12, max_row=15))
    bar.legend = None
    bar.series[0].graphicalProperties.solidFill = SAPPHIRE
    bar.series[0].graphicalProperties.line.solidFill = ROYAL
    bar.dataLabels = DataLabelList()
    bar.dataLabels.showVal = True
    bar.y_axis.majorGridlines = None
    bar.y_axis.title = "People"
    bar.height = 8
    bar.width = 14
    ws.add_chart(bar, "D22")

    _widths(ws, {"A": 42, "B": 24, "C": 20, "D": 16, "E": 3, "F": 20, "G": 12, "H": 4})


def build_workbook(data: Data, workbook_tz: str, saved_at: datetime) -> Workbook:
    wb = Workbook()
    stats = compute_stats(data.guests)
    dashboard = wb.active
    dashboard.title = C.SHEET_DASHBOARD
    guests = wb.create_sheet(C.SHEET_GUESTS)
    history = wb.create_sheet(C.SHEET_HISTORY)
    wishlist = wb.create_sheet(C.SHEET_WISHLIST)
    settings = wb.create_sheet(C.SHEET_SETTINGS)
    logs = wb.create_sheet(C.SHEET_LOGS)
    admins = wb.create_sheet(C.SHEET_ADMINS)

    _build_guests(guests, data, workbook_tz)
    _build_history(history, data, workbook_tz)
    _build_wishlist(wishlist, data, workbook_tz)
    _build_settings(settings, data)
    _build_logs(logs, data, workbook_tz)
    _build_admins(admins, data, workbook_tz)
    _build_dashboard(dashboard, data, stats, to_local_naive(saved_at, workbook_tz))

    tab_colors = (ROYAL, SAPPHIRE, NAVY, "6C8EBF", SILVER, "8A8FA3", "4A5568")
    for ws, color in zip(wb.worksheets, tab_colors):
        ws.sheet_properties.tabColor = color

    # Ask Excel to recalculate every formula when the file is opened.
    wb.calculation = CalcProperties(fullCalcOnLoad=True, calcMode="auto")
    wb.properties.title = "Birthday Management"
    wb.properties.creator = "Royal Seventeen"
    return wb
