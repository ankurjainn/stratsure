"""Open the uploaded workbook and read the SynApps MS table."""
import io
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

import openpyxl
from openpyxl.cell.cell import Cell
from openpyxl.utils import get_column_letter
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from reviewer import config
from reviewer.models import Finding, Severity

# How many formula cells the "no saved value" warning names as examples.
FORMULA_EXAMPLES = 5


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


def existing_cells(ws: Worksheet) -> Iterable[Cell]:
    """Cells stored in the file, in row-major order.

    ws.iter_rows()/ws.cell() create a cell for every coordinate up to max_row x max_column,
    so one stray cell at row 1,048,576 would cost minutes and gigabytes. This walks only
    the cells openpyxl actually loaded (ws._cells has been stable across openpyxl 2.x-3.x).
    """
    return (ws._cells[key] for key in sorted(ws._cells))


def find_sheet(wb: Workbook, name: str) -> tuple[str | None, Finding | None]:
    """Find a sheet by name, ignoring case and surrounding spaces.

    Returns (actual sheet name or None, a WARNING when the name only loosely matched).
    """
    if name in wb.sheetnames:
        return name, None
    for actual in wb.sheetnames:
        if actual.strip().casefold() == name.casefold():
            return actual, Finding(
                Severity.WARNING, config.CHECK_STRUCTURE, actual,
                f"Sheet '{actual}' was used as '{name}'; rename it to exactly '{name}'",
            )
    return None, None


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _structure_error(message: str) -> Finding:
    return Finding(Severity.ERROR, config.CHECK_STRUCTURE, config.SYNAPPS_SHEET, message)


def _find_header(ws: Worksheet) -> tuple[int, dict[str, list[int]]]:
    """Return (header_row, {column name: column indexes, left to right}) for the best-matching row.

    (0, {}) if none. A name listed more than once appears on the header row more than once.
    """
    by_row: dict[int, dict[str, list[int]]] = {}
    for cell in existing_cells(ws):
        if cell.row > config.HEADER_SEARCH_ROWS:
            continue
        name = _text(cell.value).strip()
        if name in config.REQUIRED_COLUMNS:
            by_row.setdefault(cell.row, {}).setdefault(name, []).append(cell.column)
    best_row, best_cols = 0, {}
    for row in sorted(by_row):
        if len(by_row[row]) > len(best_cols):
            best_row, best_cols = row, by_row[row]
    return best_row, best_cols


def _duplicate_header(sheet_name: str, header_row: int, name: str, columns: list[int]) -> Finding:
    letters = [get_column_letter(c) for c in columns]
    return Finding(
        Severity.WARNING, config.CHECK_STRUCTURE, sheet_name,
        f"Column '{name}' appears more than once on row {header_row} "
        f"(columns {', '.join(letters[:-1])} and {letters[-1]}); only column {letters[0]} was checked",
        cell=f"{letters[1]}{header_row}", row=header_row, column=name,
    )


def _merged_values(ws: Worksheet, columns: set[int], header_row: int) -> dict[tuple[int, int], Any]:
    """Value of each merged range's top-left cell, copied to every cell the range covers."""
    filled = {}
    for rng in ws.merged_cells.ranges:
        value = ws.cell(row=rng.min_row, column=rng.min_col).value
        for r in range(max(rng.min_row, header_row + 1), rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                if c in columns:
                    filled[(r, c)] = value
    return filled


def read_synapps(values_wb: Workbook) -> SynappsData:
    sheet_name, name_warning = find_sheet(values_wb, config.SYNAPPS_SHEET)
    if sheet_name is None:
        return SynappsData(findings=[_structure_error(f"Sheet '{config.SYNAPPS_SHEET}' not found")])

    ws = values_wb[sheet_name]
    data = SynappsData(findings=[name_warning] if name_warning else [])
    header_row, header_cols = _find_header(ws)
    cols = {name: columns[0] for name, columns in header_cols.items()}
    if not cols:
        data.findings.append(_structure_error(
            f"Header row not found in the first {config.HEADER_SEARCH_ROWS} rows "
            f"(looked for: {', '.join(config.REQUIRED_COLUMNS)})"
        ))
        return data

    data.present_columns = set(cols)
    data.findings.extend(_duplicate_header(sheet_name, header_row, name, columns)
                         for name, columns in header_cols.items() if len(columns) > 1)
    missing = [c for c in config.REQUIRED_COLUMNS if c not in cols]
    if missing:
        data.findings.append(_structure_error(
            f"Missing column(s) on row {header_row}: {', '.join(missing)}. Checks that need them were skipped."
        ))

    wanted = set(cols.values())
    grid = {(cell.row, cell.column): cell.value for cell in existing_cells(ws)
            if cell.row > header_row and cell.column in wanted}
    grid.update(_merged_values(ws, wanted, header_row))

    for r in sorted({r for r, _ in grid}):
        values = {name: _text(grid.get((r, c))) for name, c in cols.items()}
        if any(v.strip() for v in values.values()):
            cells = {name: f"{get_column_letter(c)}{r}" for name, c in cols.items()}
            data.rows.append(SynRow(row=r, values=values, cells=cells))
    return data


def formula_cache_finding(values_wb: Workbook, formulas_wb: Workbook, sheet_names: list[str]) -> Finding | None:
    """WARNING when the checked sheets have formulas but none of them has a saved value.

    Excel saves a value for every formula, so a calculated file always has some. A file
    written by another tool has none, and every formula would read as blank. (A formula
    that returns "" in an Excel-saved file also reads as blank, so single blanks are
    not reported.)
    """
    missing: list[str] = []
    for name in sheet_names:
        values_ws = values_wb[name]
        for cell in existing_cells(formulas_wb[name]):
            if cell.data_type != "f":
                continue
            if values_ws.cell(row=cell.row, column=cell.column).value is not None:
                return None
            missing.append(f"{name}!{cell.coordinate}")
    if not missing:
        return None
    examples = ", ".join(missing[:FORMULA_EXAMPLES]) + (", …" if len(missing) > FORMULA_EXAMPLES else "")
    return Finding(
        Severity.WARNING, config.CHECK_STRUCTURE, sheet_names[0],
        f"Formulas have no saved value (e.g. {examples}); open the file in Excel, save it, and re-upload.",
    )
