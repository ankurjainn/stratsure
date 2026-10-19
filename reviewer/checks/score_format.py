"""Check 1: championChallengerScore must look like '<num> <= ..<= <num>' with low <= high."""
import re

from reviewer import config
from reviewer.loader import SynRow
from reviewer.models import Finding, Severity


def _problem(text: str) -> str | None:
    if not text:
        return "Score range is blank"
    if text in config.EXCEL_ERRORS:
        return config.EXCEL_ERROR_MESSAGE
    if not config.SCORE_PATTERN.match(text):
        message = "Score range format is wrong"
        if any(ch.isspace() and ch != " " for ch in text):
            message += " (contains a non-standard space character)"
        return message
    low, high = (int(n) for n in re.findall(r"\d+", text))
    if low > high:
        return "Lower bound greater than upper bound"
    return None


def check_score_format(rows: list[SynRow]) -> list[Finding]:
    findings = []
    for row in rows:
        value = row.values[config.COL_SCORE]
        message = _problem(value.strip())
        if message:
            findings.append(Finding(
                Severity.ERROR, config.CHECK_SCORE, config.SYNAPPS_SHEET, message,
                cell=row.cells[config.COL_SCORE], row=row.row, column=config.COL_SCORE,
                value=value, expected=config.SCORE_EXPECTED,
            ))
    return findings
