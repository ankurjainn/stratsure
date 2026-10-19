import io

import openpyxl

from reviewer.models import Finding, Report, Severity
from tests.helpers import make_workbook


def test_counts_include_all_severities():
    r = Report("f.xlsx", [Finding(Severity.WARNING, "X", "S", "m")], [])
    assert r.counts() == {Severity.ERROR: 0, Severity.WARNING: 1, Severity.INFO: 0}


def test_passed_false_when_any_error():
    r = Report("f.xlsx", [Finding(Severity.ERROR, "X", "S", "m"),
                          Finding(Severity.INFO, "Y", "S", "m")], [])
    assert r.passed is False


def test_passed_true_with_only_warnings_and_info():
    r = Report("f.xlsx", [Finding(Severity.WARNING, "X", "S", "m")], [])
    assert r.passed is True


def test_counts_by_check_groups_by_label():
    fs = [Finding(Severity.ERROR, "A", "S", "m"), Finding(Severity.ERROR, "A", "S", "m"),
          Finding(Severity.WARNING, "B", "S", "m")]
    by_check = Report("f", fs, []).counts_by_check()
    assert by_check["A"][Severity.ERROR] == 2
    assert by_check["B"][Severity.ERROR] == 0
    assert by_check["B"][Severity.WARNING] == 1


def test_make_workbook_roundtrip():
    data = make_workbook({"S": [["a", None], [None, "b"]]})
    ws = openpyxl.load_workbook(io.BytesIO(data))["S"]
    assert ws["A1"].value == "a" and ws["B2"].value == "b" and ws["B1"].value is None
