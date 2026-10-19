"""Checks 2 & 3: TrustIndex / DecisionTable depend on the LumberJack flag.

LumberJack = Y      -> both must be 17 characters.
LumberJack not Y    -> both must be N/A (blank is a warning).
An unrecognised LumberJack value (e.g. "Yes") is treated as not Y and gets a warning.
"""
from reviewer import config
from reviewer.loader import SynRow
from reviewer.models import Finding, Severity

_DEPENDENT_COLUMNS = (config.COL_TI, config.COL_DT)
_FLAG_EXPECTED = f"{config.LUMBERJACK_YES}, N or {config.NA_VALUE}"


def is_lumberjack(row: SynRow) -> bool:
    return row.values.get(config.COL_LJ, "").strip().upper() == config.LUMBERJACK_YES


def _finding(row: SynRow, severity: Severity, check: str, column: str, message: str, expected: str) -> Finding:
    return Finding(
        severity, check, config.SYNAPPS_SHEET, message,
        cell=row.cells[column], row=row.row, column=column,
        value=row.values[column], expected=expected,
    )


def _check_yes(row: SynRow) -> list[Finding]:
    findings = []
    if row.values[config.COL_LJ].strip() != config.LUMBERJACK_YES:
        findings.append(_finding(row, Severity.ERROR, config.CHECK_LJ_YES, config.COL_LJ,
                                 "LumberJack should be uppercase 'Y'", config.LUMBERJACK_YES))
    for column in _DEPENDENT_COLUMNS:
        if column not in row.values:
            continue
        text = row.values[column].strip()
        length = len(text)
        if text in config.EXCEL_ERRORS:
            findings.append(_finding(row, Severity.ERROR, config.CHECK_LJ_YES, column,
                                     config.EXCEL_ERROR_MESSAGE, f"{config.TREE_NAME_LENGTH} characters"))
        elif length != config.TREE_NAME_LENGTH:
            findings.append(_finding(row, Severity.ERROR, config.CHECK_LJ_YES, column,
                                     f"Expected {config.TREE_NAME_LENGTH} characters, found {length}",
                                     f"{config.TREE_NAME_LENGTH} characters"))
    return findings


def _check_no(row: SynRow) -> list[Finding]:
    findings = []
    flag = row.values[config.COL_LJ]
    if flag.strip() in config.EXCEL_ERRORS:
        findings.append(_finding(row, Severity.ERROR, config.CHECK_LJ_NO, config.COL_LJ,
                                 config.EXCEL_ERROR_MESSAGE, _FLAG_EXPECTED))
    elif flag.strip() not in config.LUMBERJACK_KNOWN:
        findings.append(_finding(row, Severity.WARNING, config.CHECK_LJ_NO, config.COL_LJ,
                                 f"Unrecognised LumberJack value '{flag}'; treated as not Y", _FLAG_EXPECTED))
    for column in _DEPENDENT_COLUMNS:
        if column not in row.values:
            continue
        text = row.values[column].strip()
        if text == config.NA_VALUE:
            continue
        if not text:
            findings.append(_finding(row, Severity.WARNING, config.CHECK_LJ_NO, column,
                                     f"Blank; expected {config.NA_VALUE}", config.NA_VALUE))
        elif text in config.EXCEL_ERRORS:
            findings.append(_finding(row, Severity.ERROR, config.CHECK_LJ_NO, column,
                                     config.EXCEL_ERROR_MESSAGE, config.NA_VALUE))
        else:
            findings.append(_finding(row, Severity.ERROR, config.CHECK_LJ_NO, column,
                                     f"Expected {config.NA_VALUE} when LumberJack is not Y", config.NA_VALUE))
    return findings


def check_lumberjack(rows: list[SynRow]) -> list[Finding]:
    findings = []
    for row in rows:
        findings.extend(_check_yes(row) if is_lumberjack(row) else _check_no(row))
    return findings
