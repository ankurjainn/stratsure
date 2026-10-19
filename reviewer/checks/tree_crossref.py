"""Check 4: tree names in a SynApps column must match the names defined on a reference sheet."""
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import column_index_from_string, coordinate_from_string

from reviewer import config
from reviewer.checks.lumberjack import is_lumberjack
from reviewer.loader import SynRow
from reviewer.models import Finding, Severity, TreeRef


def _used_but_not_defined(rows: list[SynRow], column: str, sheet_name: str, defined: set[str]) -> list[Finding]:
    usage: dict[str, list[SynRow]] = {}
    for row in rows:
        name = row.values.get(column, "").strip()
        if name and is_lumberjack(row):
            usage.setdefault(name, []).append(row)

    findings = []
    for name, using_rows in usage.items():
        if name in defined:
            continue
        first = using_rows[0]
        row_list = ", ".join(str(r.row) for r in using_rows)
        findings.append(Finding(
            Severity.ERROR, config.CHECK_UNDEFINED, config.SYNAPPS_SHEET,
            f"Not found on '{sheet_name}' (used in rows {row_list})",
            cell=first.cells[column], row=first.row, column=column, value=name,
        ))
    return findings


def _defined_but_unused(rows: list[SynRow], column: str, sheet_name: str, refs: list[TreeRef]) -> list[Finding]:
    used = {row.values.get(column, "").strip() for row in rows}
    return [
        Finding(Severity.WARNING, config.CHECK_UNUSED, sheet_name,
                f"Defined on '{sheet_name}' but not used in {config.SYNAPPS_SHEET}",
                cell=ref.cell, row=coordinate_from_string(ref.cell)[1], value=ref.name)
        for ref in refs if ref.name not in used
    ]


def _placement(sheet_name: str, refs: list[TreeRef]) -> list[Finding]:
    rule = config.PLACEMENT.get(sheet_name)
    if not rule:
        return []
    findings = []
    for ref in refs:
        col_letter, row = coordinate_from_string(ref.cell)
        if "rows" in rule:
            low, high = rule["rows"]
            outside, where = not (low <= row <= high), f"rows {low}–{high}"
        else:
            low, high = rule["cols"]
            col = column_index_from_string(col_letter)
            outside = not (low <= col <= high)
            where = f"columns {get_column_letter(low)}–{get_column_letter(high)}"
        if outside:
            findings.append(Finding(
                Severity.INFO, config.CHECK_PLACEMENT, sheet_name, f"Outside expected {where}",
                cell=ref.cell, row=row, value=ref.name,
            ))
    return findings


def check_tree_crossref(rows: list[SynRow], column: str, sheet_name: str, refs: list[TreeRef]) -> list[Finding]:
    defined = {ref.name for ref in refs}
    return (
        _used_but_not_defined(rows, column, sheet_name, defined)
        + _defined_but_unused(rows, column, sheet_name, refs)
        + _placement(sheet_name, refs)
    )
