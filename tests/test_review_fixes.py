"""Regression tests for the final-review findings."""
import io
import re
import time
from importlib.metadata import version
from pathlib import Path

import openpyxl

from reviewer.models import Severity
from reviewer.runner import run_review
from tests.helpers import make_workbook, with_cached_values

HDR = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]
ROW = ["0 <= ..<= 299", "Y", "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260713"]
REF_SHEETS = {
    "PD Tree": [["PD TREE FOR CCC", None], [None, "CORFTETXRXS260720"]],
    "Trust Index": [["TRUST INDEX FOR CCC", None], [None, "CORFTTIXRXS260720"]],
    "Decision Table": [["CCC- POS", None], [None, "CORFTTDXRRS260713"]],
}


def clean_sheets():
    return {"SynApps MS": [HDR, ROW], **REF_SHEETS}


def formula_warnings(report):
    return [f for f in report.findings if "open the file in Excel" in f.message]


# Important 1: a stray cell far down a sheet must not make the review hang.
def test_stray_cells_far_down_sheets_stay_fast():
    wb = openpyxl.load_workbook(io.BytesIO(make_workbook(clean_sheets())))
    wb["SynApps MS"].cell(row=1048576, column=26, value="note")
    wb["Decision Table"].cell(row=200000, column=26, value="note")
    buf = io.BytesIO()
    wb.save(buf)
    start = time.perf_counter()
    report = run_review(buf.getvalue(), "x.xlsx")
    assert time.perf_counter() - start < 5
    assert report.findings == []


# Important 2: formulas without a saved value on a reference sheet get the same warning.
def test_reference_sheet_formula_without_value_warns():
    sheets = clean_sheets()
    sheets["Decision Table"] = [["CCC- POS", None], [None, '="CORFTTDXRRS"&"260713"']]
    assert len(formula_warnings(run_review(make_workbook(sheets), "x.xlsx"))) == 1


# Important 3: a file Excel calculated, where one formula returns "", must not warn.
def test_formula_returning_empty_string_in_calculated_file_does_not_warn():
    sheets = clean_sheets()
    sheets["SynApps MS"] = [HDR,
                            ["0 <= ..<= 299", "Y", "CORFTETXRXS260720", '="CORFTTIXRXS"&"260720"', "CORFTTDXRRS260713"],
                            ["0 <= ..<= 999", "N/A", "CITYTETXXXB082225", '=IF(1=1,"N/A","")', '=IF(1=0,"N/A","")']]
    data = with_cached_values(make_workbook(sheets), 1, {"D2": "CORFTTIXRXS260720", "D3": "N/A", "E3": ""})
    report = run_review(data, "x.xlsx")
    assert formula_warnings(report) == []


def test_never_calculated_file_still_warns_and_names_a_cell():
    sheets = clean_sheets()
    sheets["SynApps MS"] = [HDR, ["0 <= ..<= 299", "Y", "CORFTETXRXS260720", '="CORFTTIXRXS"&"260720"', "CORFTTDXRRS260713"]]
    warnings = formula_warnings(run_review(make_workbook(sheets), "x.xlsx"))
    assert len(warnings) == 1 and "SynApps MS!D2" in warnings[0].message


# Important 4: requirements must not allow a Streamlit older than the one the app is tested on.
def test_streamlit_floor_matches_tested_version():
    req = (Path(__file__).resolve().parents[1] / "requirements.txt").read_text()
    floor = re.search(r"streamlit>=(\d+)\.(\d+)", req)
    installed = tuple(int(x) for x in version("streamlit").split(".")[:2])
    assert floor and (int(floor[1]), int(floor[2])) == installed


# Important 5: sheet names with stray spaces / different capitals are still found.
def test_sheet_names_matched_ignoring_case_and_spaces():
    sheets = {"SynApps MS ": [HDR, ROW], "pd tree": REF_SHEETS["PD Tree"],
              "Trust Index": REF_SHEETS["Trust Index"], "Decision Table": REF_SHEETS["Decision Table"]}
    report = run_review(make_workbook(sheets), "x.xlsx")
    assert not any(f.severity is Severity.ERROR for f in report.findings)
    names = [f for f in report.findings if f.check == "Structure"]
    assert len(names) == 2 and all(f.severity is Severity.WARNING for f in names)
    assert "'SynApps MS '" in names[0].message
    assert len(report.inventory) == 3


# Upgraded Minor 1: a merged LumberJack cell applies to every row it covers.
def test_merged_lumberjack_cell_applies_to_all_rows():
    sheets = clean_sheets()
    sheets["SynApps MS"] = [HDR, ROW, ["300 <= ..<= 999", None, "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260713"]]
    wb = openpyxl.load_workbook(io.BytesIO(make_workbook(sheets)))
    wb["SynApps MS"].merge_cells("B2:B3")
    buf = io.BytesIO()
    wb.save(buf)
    assert run_review(buf.getvalue(), "x.xlsx").findings == []
