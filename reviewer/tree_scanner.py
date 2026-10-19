"""Find tree names anywhere on a reference sheet (PD Tree, Trust Index, Decision Table)."""
from dataclasses import dataclass, field

from openpyxl.worksheet.worksheet import Worksheet

from reviewer import config
from reviewer.models import Finding, Severity, TreeRef


@dataclass
class ScanResult:
    refs: list[TreeRef] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


def _is_suspect(text: str) -> bool:
    return (
        text.isascii()
        and text.isalnum()
        and config.SUSPECT_MIN_LEN <= len(text) <= config.SUSPECT_MAX_LEN
        and any(ch.isalpha() for ch in text)
        and any(ch.isdigit() for ch in text)
    )


def scan_sheet(ws: Worksheet, sheet_name: str) -> ScanResult:
    result = ScanResult()
    for row in ws.iter_rows():
        for cell in row:
            if not isinstance(cell.value, str):
                continue
            raw = cell.value
            text = raw.strip()
            if config.TREE_NAME_PATTERN.match(text):
                result.refs.append(TreeRef(text, sheet_name, cell.coordinate))
                if raw != text:
                    result.findings.append(Finding(
                        Severity.WARNING, config.CHECK_WHITESPACE, sheet_name,
                        "Hidden leading/trailing spaces", cell=cell.coordinate, row=cell.row, value=raw,
                    ))
            elif _is_suspect(text):
                result.findings.append(Finding(
                    Severity.WARNING, config.CHECK_SUSPECT, sheet_name,
                    "Looks like a malformed tree name (expected 17 characters: 11 letters/digits + 6 digits)",
                    cell=cell.coordinate, row=cell.row, value=raw,
                ))
    return result
