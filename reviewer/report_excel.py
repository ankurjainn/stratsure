"""Export a Report as a downloadable .xlsx (Summary, Findings, Tree Inventory)."""
import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from reviewer.models import Report, Severity

FINDING_COLUMNS = ["Severity", "Check", "Sheet", "Cell", "Row", "Column", "Value", "Expected", "Message"]
SEVERITY_FILL = {
    Severity.ERROR: PatternFill("solid", fgColor="FFC7CE"),
    Severity.WARNING: PatternFill("solid", fgColor="FFEB9C"),
    Severity.INFO: PatternFill("solid", fgColor="DDEBF7"),
}
MAX_COLUMN_WIDTH = 60
BOLD = Font(bold=True)


def _append(ws, values: list) -> None:
    """Append a row, keeping text that starts with '=' as text instead of a formula."""
    ws.append(values)
    for cell in ws[ws.max_row]:
        if isinstance(cell.value, str) and cell.value.startswith("="):
            cell.data_type = "s"


def _header(ws, values: list[str]) -> None:
    _append(ws, values)
    for cell in ws[ws.max_row]:
        cell.font = BOLD


def _autosize(ws) -> None:
    widths: dict[int, int] = {}
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is not None:
                widths[cell.column] = max(widths.get(cell.column, 0), len(str(cell.value)))
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = min(width + 2, MAX_COLUMN_WIDTH)


def _summary(ws, report: Report, run_at: datetime) -> None:
    ws.title = "Summary"
    ws.append(["Peer Review Report"])
    ws["A1"].font = Font(bold=True, size=14)
    _append(ws, ["File", report.file_name])
    _append(ws, ["Run at", run_at.strftime("%Y-%m-%d %H:%M")])
    _append(ws, ["Result", "PASS" if report.passed else "FAIL"])
    ws.append([])
    _header(ws, ["Check", "Error", "Warning", "Info"])
    for check, counts in report.counts_by_check().items():
        _append(ws, [check, counts[Severity.ERROR], counts[Severity.WARNING], counts[Severity.INFO]])
    _autosize(ws)


def _findings(ws, report: Report) -> None:
    _header(ws, FINDING_COLUMNS)
    for f in report.findings:
        _append(ws, [f.severity.value, f.check, f.sheet, f.cell, f.row, f.column, f.value, f.expected, f.message])
        for cell in ws[ws.max_row]:
            cell.fill = SEVERITY_FILL[f.severity]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(FINDING_COLUMNS))}{ws.max_row}"
    _autosize(ws)


def _inventory(ws, report: Report) -> None:
    _header(ws, ["Sheet", "Name", "Cell"])
    for ref in report.inventory:
        _append(ws, [ref.sheet, ref.name, ref.cell])
    _autosize(ws)


def build_report_xlsx(report: Report, run_at: datetime | None = None) -> bytes:
    wb = Workbook()
    _summary(wb.active, report, run_at or datetime.now())
    _findings(wb.create_sheet("Findings"), report)
    _inventory(wb.create_sheet("Tree Inventory"), report)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
