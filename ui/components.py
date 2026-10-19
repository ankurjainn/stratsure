"""HTML building blocks for the StratSure Review page.

Every value that comes from the uploaded workbook is passed through html.escape(),
because these fragments are rendered as raw HTML.
"""
from dataclasses import dataclass
from html import escape

from reviewer import config
from reviewer.models import Finding, Report, Severity

# Checks always shown in the summary, in this order; any other check appears only when it has findings.
CORE_CHECKS = (
    config.CHECK_SCORE, config.CHECK_LJ_YES, config.CHECK_LJ_NO,
    config.CHECK_UNDEFINED, config.CHECK_UNUSED, config.CHECK_PLACEMENT,
)
# result label -> CSS dot class
RESULT_DOT = {"Passed": "ok", "Failed": "e", "Review": "w", "Note": "i"}
SEVERITY_DOT = {Severity.ERROR: "e", Severity.WARNING: "w", Severity.INFO: "i"}
SEVERITY_PLURAL = {Severity.ERROR: "Errors", Severity.WARNING: "Warnings", Severity.INFO: "Info"}
SEVERITY_HINT = {Severity.ERROR: "Must fix", Severity.WARNING: "Review before sign-off", Severity.INFO: "Notes only"}


@dataclass(frozen=True)
class SummaryRow:
    check: str
    errors: int
    warnings: int
    info: int

    @property
    def result(self) -> str:
        if self.errors:
            return "Failed"
        if self.warnings:
            return "Review"
        if self.info:
            return "Note"
        return "Passed"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _dot(kind: str) -> str:
    return f'<span class="ss-dot ss-dot-{kind}"></span>'


def _num(n: int) -> str:
    return f'<td class="ss-r">{n}</td>' if n else '<td class="ss-r ss-zero">—</td>'


def summary_rows(report: Report) -> list[SummaryRow]:
    by_check = report.counts_by_check()
    extra = [c for c in by_check if c not in CORE_CHECKS]
    rows = []
    for check in (*CORE_CHECKS, *extra):
        c = by_check.get(check, {})
        rows.append(SummaryRow(check, c.get(Severity.ERROR, 0), c.get(Severity.WARNING, 0), c.get(Severity.INFO, 0)))
    return rows


def summary_table_html(report: Report) -> str:
    rows = summary_rows(report)
    body = "".join(
        f"<tr><td>{escape(r.check)}</td>{_num(r.errors)}{_num(r.warnings)}{_num(r.info)}"
        f"<td>{_dot(RESULT_DOT[r.result])}{r.result}</td></tr>"
        for r in rows
    )
    total = len(report.findings)
    return (
        '<div class="ss-panel">'
        f'<div class="ss-panel-h"><span class="ss-t">Summary by check</span>'
        f'<span class="ss-s">{_plural(len(rows), "check")} · {_plural(total, "finding")}</span></div>'
        '<table class="ss-table"><thead><tr><th>Check</th><th class="ss-r">Errors</th>'
        '<th class="ss-r">Warnings</th><th class="ss-r">Info</th><th>Result</th></tr></thead>'
        f'<tbody class="ss-numeric">{body}</tbody></table></div>'
    )


def default_group(report: Report) -> Severity:
    counts = report.counts()
    return next((s for s in Severity if counts[s]), Severity.ERROR)


def _sub(text: str | None, prefix: str = "") -> str:
    return f'<div class="ss-sub">{prefix}{escape(text)}</div>' if text else ""


def _finding_row(f: Finding) -> str:
    value = escape(f.value) if f.value else '<span class="ss-zero">blank</span>'
    return (
        "<tr>"
        f'<td class="ss-mono ss-loc">{escape(f.cell or "—")} <i>· {escape(f.sheet)}</i></td>'
        f"<td>{escape(f.check)}{_sub(f.column)}</td>"
        f'<td class="ss-mono ss-val">{value}</td>'
        f"<td>{escape(f.message)}{_sub(f.expected, 'Expected: ')}</td>"
        "</tr>"
    )


def findings_table_html(findings: list[Finding]) -> str:
    if not findings:
        return '<div class="ss-empty">No findings in this group.</div>'
    body = "".join(_finding_row(f) for f in findings)
    return (
        '<table class="ss-table"><thead><tr><th style="width:18%">Location</th><th style="width:22%">Check</th>'
        '<th style="width:22%">Value</th><th>Issue</th></tr></thead>'
        f"<tbody>{body}</tbody></table>"
    )


def inventory_table_html(report: Report) -> str:
    if not report.inventory:
        body = '<div class="ss-empty">No tree names found on the reference sheets.</div>'
        count = "0 tree names"
    else:
        sheets: dict[str, list] = {}
        for ref in report.inventory:
            sheets.setdefault(ref.sheet, []).append(ref)
        rows = []
        for sheet, refs in sheets.items():
            usage = report.tree_usage.get(sheet, {})
            rows.append(f'<tr class="ss-grp"><td colspan="4">{escape(sheet)} · {len(refs)}</td></tr>')
            for ref in refs:
                used = usage.get(ref.name, 0)
                used_html = _plural(used, "row") if used else '<span class="ss-zero">Not used</span>'
                rows.append(
                    f"<tr><td>{escape(sheet)}</td><td class=\"ss-mono\">{escape(ref.name)}</td>"
                    f'<td class="ss-mono">{escape(ref.cell)}</td><td class="ss-numeric">{used_html}</td></tr>'
                )
        body = (
            '<table class="ss-table"><thead><tr><th style="width:24%">Sheet</th><th>Tree name</th>'
            '<th style="width:14%">Cell</th><th style="width:22%">Used in SynApps MS</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
        )
        count = f"{_plural(len(report.inventory), 'tree name')} found on {_plural(len(sheets), 'sheet')}"
    return (
        '<div class="ss-panel">'
        f'<div class="ss-panel-h"><span class="ss-t">Tree inventory</span><span class="ss-s">{count}</span></div>'
        f"{body}</div>"
    )


def verdict_html(report: Report) -> str:
    counts = report.counts()
    if report.passed:
        state, badge = "pass", "PASS"
        warnings = counts[Severity.WARNING]
        message = (f"No errors · {_plural(warnings, 'warning')} to review" if warnings
                   else "No errors or warnings")
    else:
        state, badge = "fail", "FAIL"
        errors = counts[Severity.ERROR]
        message = f"{_plural(errors, 'error')} must be fixed before sign-off"
    return (
        f'<div class="ss-verdict ss-verdict-{state}"><span class="ss-badge">{badge}</span>'
        f'<span class="ss-file">{escape(report.file_name)}</span><span class="ss-msg">{message}</span></div>'
    )


def stats_html(report: Report) -> str:
    counts = report.counts()
    cards = "".join(
        f'<div class="ss-stat"><div class="ss-stat-l">{_dot(SEVERITY_DOT[s])}{SEVERITY_PLURAL[s]}</div>'
        f'<div class="ss-stat-n">{counts[s]}</div><div class="ss-stat-h">{SEVERITY_HINT[s]}</div></div>'
        for s in Severity
    )
    return f'<div class="ss-stats ss-numeric">{cards}</div>'


def results_meta(report: Report) -> str:
    return f"{_plural(report.synapps_rows, 'SynApps row')} · {_plural(len(report.tree_usage), 'reference sheet')}"
