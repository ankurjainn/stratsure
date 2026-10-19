"""Run every check on an uploaded workbook and collect a Report."""
from reviewer import config
from reviewer.checks.lumberjack import check_lumberjack
from reviewer.checks.score_format import check_score_format
from reviewer.checks.tree_crossref import check_tree_crossref
from reviewer.checks.whitespace import check_whitespace
from reviewer.loader import load_workbook, read_synapps
from reviewer.models import Finding, Report, Severity, TreeRef
from reviewer.tree_scanner import scan_sheet


def run_review(data: bytes, file_name: str) -> Report:
    """Raises WorkbookLoadError if the file can't be opened; every other problem is a finding."""
    values_wb, formulas_wb = load_workbook(data)
    report = Report(file_name)

    synapps = read_synapps(values_wb, formulas_wb)
    report.findings.extend(synapps.findings)
    rows, present = synapps.rows, synapps.present_columns

    refs_by_sheet: dict[str, list[TreeRef]] = {}
    for _, sheet_name in config.CROSSCHECK_PAIRS:
        if sheet_name not in values_wb.sheetnames:
            report.findings.append(Finding(
                Severity.ERROR, config.CHECK_STRUCTURE, sheet_name, f"Sheet '{sheet_name}' not found",
            ))
            continue
        scan = scan_sheet(values_wb[sheet_name], sheet_name)
        report.findings.extend(scan.findings)
        report.inventory.extend(scan.refs)
        refs_by_sheet[sheet_name] = scan.refs

    report.findings.extend(check_whitespace(rows))
    if config.COL_SCORE in present:
        report.findings.extend(check_score_format(rows))
    if {config.COL_LJ, config.COL_TI, config.COL_DT} <= present:
        report.findings.extend(check_lumberjack(rows))
    for column, sheet_name in config.CROSSCHECK_PAIRS:
        if config.COL_LJ in present and column in present and sheet_name in refs_by_sheet:
            report.findings.extend(check_tree_crossref(rows, column, sheet_name, refs_by_sheet[sheet_name]))
    return report
