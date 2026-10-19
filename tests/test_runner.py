from pathlib import Path

import pytest

from reviewer.loader import WorkbookLoadError
from reviewer.models import Severity
from reviewer.runner import run_review
from tests.helpers import make_workbook

HDR = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]
ROW = ["0 <= ..<= 299", "Y", "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260713"]
REF_SHEETS = {
    "PD Tree": [["PD TREE FOR CCC", None], [None, "CORFTETXRXS260720"]],
    "Trust Index": [["TRUST INDEX FOR CCC", None], [None, "CORFTTIXRXS260720"]],
    "Decision Table": [["CCC- POS", None], [None, "CORFTTDXRRS260713"]],
}


def test_clean_workbook_passes_with_full_inventory():
    r = run_review(make_workbook({"SynApps MS": [HDR, ROW], **REF_SHEETS}), "x.xlsx")
    assert r.findings == [] and r.passed is True and r.file_name == "x.xlsx"
    assert [ref.sheet for ref in r.inventory] == ["PD Tree", "Trust Index", "Decision Table"]


def test_invalid_file_raises():
    with pytest.raises(WorkbookLoadError):
        run_review(b"garbage", "x.xlsx")


def test_missing_reference_sheet_reported_and_others_run():
    sheets = {"SynApps MS": [HDR, ROW], "PD Tree": REF_SHEETS["PD Tree"], "Decision Table": REF_SHEETS["Decision Table"]}
    r = run_review(make_workbook(sheets), "x.xlsx")
    assert any(f.check == "Structure" and "Trust Index" in f.message for f in r.findings)
    assert not any(f.check != "Structure" and "Trust Index" in f.message for f in r.findings)
    assert r.passed is False


def test_missing_lumberjack_column_skips_dependent_checks():
    hdr = [h for h in HDR if h != "LumberJack"]
    row = [v for h, v in zip(HDR, ROW) if h != "LumberJack"]
    r = run_review(make_workbook({"SynApps MS": [hdr, row], **REF_SHEETS}), "x.xlsx")
    assert {f.check for f in r.findings} <= {"Structure", "Score format", "Hidden spaces",
                                            "Tree placement", "Malformed tree name"}
    assert any(f.check == "Structure" and "LumberJack" in f.message for f in r.findings)


GOLDEN = Path(__file__).resolve().parents[1] / "CityFurniture_2482424.xlsx"


@pytest.mark.skipif(not GOLDEN.exists(), reason="client sample workbook not present")
def test_golden_cityfurniture():
    r = run_review(GOLDEN.read_bytes(), GOLDEN.name)
    assert r.counts() == {Severity.ERROR: 9, Severity.WARNING: 6, Severity.INFO: 0}
    assert r.passed is False and len(r.inventory) == 11
    undefined = {f.value: f.message for f in r.findings if f.check == "Tree used but not defined"}
    assert set(undefined) == {"CORFTTDXRNS260723", "CORFTTDXRNS260711", "CORFTTDXRNS260712",
                              "CORFQTDXRRS260722", "CORFQTDXRNS260722", "CORFQTDXRNS260711",
                              "CORFETDXRRS260722", "CORFETDXRNS260722", "CORFETDXRNS260711"}
    assert "17, 18, 21" in undefined["CORFQTDXRRS260722"]
    blanks = sorted((f.row, f.column) for f in r.findings if f.check == "LumberJack ≠ Y")
    assert blanks == [(2, "DecisionTable"), (2, "TrustIndex"), (3, "DecisionTable"), (3, "TrustIndex"),
                      (22, "DecisionTable"), (22, "TrustIndex")]
    assert not any(f.check == "Tree placement" for f in r.findings)  # PD Tree names sit in column A


def test_report_counts_synapps_rows_and_tree_usage():
    rows = [HDR, ROW, ROW, ["0 <= ..<= 999", "N/A", "CITYTETXXXB082225", "N/A", "N/A"]]
    r = run_review(make_workbook({"SynApps MS": rows, **REF_SHEETS}), "x.xlsx")
    assert r.synapps_rows == 3
    assert r.tree_usage["PD Tree"] == {"CORFTETXRXS260720": 2}
    assert r.tree_usage["Decision Table"] == {"CORFTTDXRRS260713": 2}


@pytest.mark.skipif(not GOLDEN.exists(), reason="client sample workbook not present")
def test_golden_row_count_and_usage():
    r = run_review(GOLDEN.read_bytes(), GOLDEN.name)
    assert r.synapps_rows == 25
    assert sum(r.tree_usage["PD Tree"].values()) == 22  # every LumberJack = Y row
