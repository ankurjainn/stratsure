"""Open the uploaded workbook and read the SynApps MS table."""
import io
from dataclasses import dataclass, field
from typing import Any

import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.workbook.workbook import Workbook

from reviewer import config
from reviewer.models import Finding, Severity


class WorkbookLoadError(Exception):
    """The uploaded file could not be opened as an Excel workbook."""


@dataclass(frozen=True)
class SynRow:
    row: int
    values: dict[str, str]  # header -> raw text ("" for blank), not trimmed
    cells: dict[str, str]  # header -> cell address, e.g. "H4"


@dataclass
class SynappsData:
    rows: list[SynRow] = field(default_factory=list)
    present_columns: set[str] = field(default_factory=set)
    findings: list[Finding] = field(default_factory=list)


def load_workbook(data: bytes) -> tuple[Workbook, Workbook]:
    """Return (values_wb, formulas_wb): the file opened with cached values and with formulas."""
    try:
        values_wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
        formulas_wb = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
    except Exception as exc:
        raise WorkbookLoadError(
            "Could not open this file. Upload an .xlsx or .xlsm file that is not password-protected."
        ) from exc
    return values_wb, formulas_wb


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _structure_error(message: str) -> Finding:
    return Finding(Severity.ERROR, config.CHECK_STRUCTURE, config.SYNAPPS_SHEET, message)


def _find_header(ws) -> tuple[int, dict[str, int]]:
    """Return (header_row, {column name: column index}) for the best-matching row; (0, {}) if none."""
    best_row, best_cols = 0, {}
    for row in ws.iter_rows(min_row=1, max_row=config.HEADER_SEARCH_ROWS):
        cols: dict[str, int] = {}
        for cell in row:
            name = _text(cell.value).strip()
            if name in config.REQUIRED_COLUMNS and name not in cols:
                cols[name] = cell.column
        if len(cols) > len(best_cols):
            best_row, best_cols = row[0].row, cols
    return best_row, best_cols


def read_synapps(values_wb: Workbook, formulas_wb: Workbook) -> SynappsData:
    if config.SYNAPPS_SHEET not in values_wb.sheetnames:
        return SynappsData(findings=[_structure_error(f"Sheet '{config.SYNAPPS_SHEET}' not found")])

    ws = values_wb[config.SYNAPPS_SHEET]
    fws = formulas_wb[config.SYNAPPS_SHEET]
    header_row, cols = _find_header(ws)
    if not cols:
        return SynappsData(findings=[_structure_error(
            f"Header row not found in the first {config.HEADER_SEARCH_ROWS} rows "
            f"(looked for: {', '.join(config.REQUIRED_COLUMNS)})"
        )])

    data = SynappsData(present_columns=set(cols))
    missing = [c for c in config.REQUIRED_COLUMNS if c not in cols]
    if missing:
        data.findings.append(_structure_error(
            f"Missing column(s) on row {header_row}: {', '.join(missing)}. Checks that need them were skipped."
        ))

    formula_without_value = False
    for r in range(header_row + 1, ws.max_row + 1):
        values, cells = {}, {}
        for name, c in cols.items():
            raw = ws.cell(row=r, column=c).value
            if raw is None and fws.cell(row=r, column=c).data_type == "f":
                formula_without_value = True
            values[name] = _text(raw)
            cells[name] = f"{get_column_letter(c)}{r}"
        if any(v.strip() for v in values.values()):
            data.rows.append(SynRow(row=r, values=values, cells=cells))

    if formula_without_value:
        data.findings.append(Finding(
            Severity.WARNING, config.CHECK_STRUCTURE, config.SYNAPPS_SHEET,
            "Some formulas have no saved value; open the file in Excel, save it, and re-upload.",
        ))
    return data
