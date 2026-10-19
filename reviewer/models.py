"""Result types shared by the loader, checks, runner and report."""
from dataclasses import dataclass, field
from enum import Enum


class Severity(Enum):
    ERROR = "Error"
    WARNING = "Warning"
    INFO = "Info"


@dataclass(frozen=True)
class Finding:
    severity: Severity
    check: str
    sheet: str
    message: str
    cell: str | None = None
    row: int | None = None
    column: str | None = None
    value: str | None = None
    expected: str | None = None


@dataclass(frozen=True)
class TreeRef:
    name: str
    sheet: str
    cell: str


def _zero_counts() -> dict[Severity, int]:
    return {s: 0 for s in Severity}


@dataclass
class Report:
    file_name: str
    findings: list[Finding] = field(default_factory=list)
    inventory: list[TreeRef] = field(default_factory=list)
    synapps_rows: int = 0  # data rows read from the SynApps sheet
    # reference sheet -> defined tree name -> number of SynApps rows using it in the paired column
    tree_usage: dict[str, dict[str, int]] = field(default_factory=dict)

    def counts(self) -> dict[Severity, int]:
        counts = _zero_counts()
        for f in self.findings:
            counts[f.severity] += 1
        return counts

    def counts_by_check(self) -> dict[str, dict[Severity, int]]:
        by_check: dict[str, dict[Severity, int]] = {}
        for f in self.findings:
            by_check.setdefault(f.check, _zero_counts())[f.severity] += 1
        return by_check

    @property
    def passed(self) -> bool:
        return not any(f.severity is Severity.ERROR for f in self.findings)
