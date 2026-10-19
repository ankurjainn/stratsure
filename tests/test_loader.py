import pytest

from reviewer.loader import WorkbookLoadError, formula_cache_finding, load_workbook, read_synapps
from reviewer.models import Severity
from tests.helpers import make_workbook

HDR = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]
ROW = ["0 <= ..<= 299", "Y", "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260713"]


def read(sheet_rows, sheet_name="SynApps MS"):
    return read_synapps(load_workbook(make_workbook({sheet_name: sheet_rows}))[0])


def test_reads_rows_with_cells():
    d = read([HDR, ROW])
    assert d.rows[0].row == 2 and d.rows[0].cells["TrustIndex"] == "D2"
    assert d.rows[0].values["DecisionTable"] == "CORFTTDXRRS260713"
    assert d.present_columns == set(HDR) and d.findings == []


def test_header_not_on_first_row():
    d = read([["Strategy notes"], [None], HDR, ROW])
    assert d.rows[0].row == 4


def test_columns_in_any_order_with_extra_columns():
    d = read([["psccMidGroup"] + HDR[::-1], ["N/A"] + ROW[::-1]])
    assert d.rows[0].cells["championChallengerScore"] == "F2"
    assert d.rows[0].values["championChallengerScore"] == "0 <= ..<= 299"


def test_header_with_trailing_and_nbsp_spaces_matches():
    hdr = ["championChallengerScore", "LumberJack ", "primEligibilityTree", "TrustIndex\xa0", "DecisionTable"]
    assert read([hdr, ROW]).present_columns == set(HDR)


def test_blank_row_in_middle_is_skipped_not_terminating():
    assert [r.row for r in read([HDR, ROW, [None] * 5, ROW]).rows] == [2, 4]


def test_none_becomes_empty_string_and_values_not_trimmed():
    r = read([HDR, ["0 <= ..<= 299", "Y ", "CORFTETXRXS260720", None, "CORFTTDXRRS260713"]]).rows[0]
    assert r.values["TrustIndex"] == "" and r.values["LumberJack"] == "Y "


def test_missing_sheet_is_structure_error():
    d = read([["x"]], sheet_name="Other")
    assert d.rows == []
    assert d.findings[0].severity is Severity.ERROR and "SynApps MS" in d.findings[0].message


def test_header_row_not_found_is_structure_error():
    d = read([["a", "b"], ["c", "d"]])
    assert d.rows == [] and d.present_columns == set()
    assert len(d.findings) == 1 and "Header row not found" in d.findings[0].message


def test_missing_column_reported_others_present():
    d = read([HDR[:4], ROW[:4]])
    assert "DecisionTable" not in d.present_columns
    assert len(d.findings) == 1 and "DecisionTable" in d.findings[0].message
    assert "DecisionTable" not in d.rows[0].values


def test_invalid_bytes_raise_load_error():
    with pytest.raises(WorkbookLoadError):
        load_workbook(b"not an excel file")


def test_formula_without_cached_value_warns():
    # openpyxl writes formulas without a cached value, like non-Excel tools do
    wbs = load_workbook(make_workbook({"SynApps MS": [
        HDR, ["0 <= ..<= 299", "Y", "CORFTETXRXS260720", '="CORFTTIXRXS"&"260720"', "CORFTTDXRRS260713"]]}))
    f = formula_cache_finding(*wbs, ["SynApps MS"])
    assert f.severity is Severity.WARNING and "open the file in Excel" in f.message


def test_duplicate_header_warns_naming_both_columns():
    d = read([HDR + ["TrustIndex"], ROW + ["IGNORED"]])
    assert d.rows[0].values["TrustIndex"] == "CORFTTIXRXS260720"
    assert len(d.findings) == 1 and d.findings[0].severity is Severity.WARNING
    assert "'TrustIndex'" in d.findings[0].message and "columns D and F" in d.findings[0].message
    assert d.findings[0].cell == "F1"
