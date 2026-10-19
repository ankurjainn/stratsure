import io
from datetime import datetime

import openpyxl

from reviewer.models import Finding, Report, Severity, TreeRef
from reviewer.report_excel import build_report_xlsx

RUN_AT = datetime(2026, 10, 19, 9, 30)


def sample_report():
    return Report("f.xlsx",
                  [Finding(Severity.ERROR, "Score format", "SynApps MS", "bad", cell="H4", row=4)],
                  [TreeRef("CORFTETXRXS260720", "PD Tree", "A3")])


def open_report(report):
    return openpyxl.load_workbook(io.BytesIO(build_report_xlsx(report, RUN_AT)))


def all_values(ws):
    return {c.value for row in ws.iter_rows() for c in row if c.value is not None}


def test_three_sheets_and_finding_rows():
    wb = open_report(sample_report())
    assert wb.sheetnames == ["Summary", "Findings", "Tree Inventory"]
    findings = wb["Findings"]
    assert [c.value for c in findings[1]] == ["Severity", "Check", "Sheet", "Cell", "Row",
                                              "Column", "Value", "Expected", "Message"]
    assert [c.value for c in findings[2]][:5] == ["Error", "Score format", "SynApps MS", "H4", 4]
    assert findings["A2"].fill.fgColor.rgb.endswith("FFC7CE")
    assert findings.freeze_panes == "A2" and findings.auto_filter.ref
    assert wb["Tree Inventory"]["B2"].value == "CORFTETXRXS260720"


def test_summary_shows_fail_and_timestamp():
    values = all_values(open_report(sample_report())["Summary"])
    assert {"FAIL", "2026-10-19 09:30", "f.xlsx", "Score format"} <= values


def test_value_starting_with_equals_is_written_as_text():
    rpt = Report("f", [Finding(Severity.ERROR, "Score format", "SynApps MS", "bad", value="=1+1")], [])
    cell = open_report(rpt)["Findings"]["G2"]
    assert cell.value == "=1+1" and cell.data_type == "s"


def test_empty_report_is_pass():
    wb = open_report(Report("f", [], []))
    assert "PASS" in all_values(wb["Summary"])
    assert wb["Findings"].max_row == 1
