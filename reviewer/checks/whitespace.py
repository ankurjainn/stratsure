"""Hidden spaces: values with leading/trailing whitespace in the SynApps columns."""
from reviewer import config
from reviewer.loader import SynRow
from reviewer.models import Finding, Severity


def check_whitespace(rows: list[SynRow]) -> list[Finding]:
    findings = []
    for row in rows:
        for column, value in row.values.items():
            if value.strip() and value != value.strip():
                findings.append(Finding(
                    Severity.WARNING, config.CHECK_WHITESPACE, config.SYNAPPS_SHEET,
                    "Hidden leading/trailing spaces",
                    cell=row.cells[column], row=row.row, column=column, value=value,
                ))
    return findings
