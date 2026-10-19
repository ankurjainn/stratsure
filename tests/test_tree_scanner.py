import io

import openpyxl

from reviewer.models import Severity
from reviewer.tree_scanner import scan_sheet
from tests.helpers import make_workbook


def scan(rows):
    wb = openpyxl.load_workbook(io.BytesIO(make_workbook({"Decision Table": rows})))
    return scan_sheet(wb["Decision Table"], "Decision Table")


def grid(cells: dict[str, str]) -> list[list]:
    """Rows for make_workbook with values placed at the given A1-style addresses."""
    from openpyxl.utils.cell import column_index_from_string, coordinate_from_string
    placed = {}
    for addr, v in cells.items():
        col, row = coordinate_from_string(addr)
        placed[(row, column_index_from_string(col))] = v
    max_r = max(r for r, _ in placed)
    max_c = max(c for _, c in placed)
    return [[placed.get((r, c)) for c in range(1, max_c + 1)] for r in range(1, max_r + 1)]


def test_finds_names_anywhere():
    s = scan(grid({"A3": "CORFTETXRXS260720", "W3": "CORFTTDXRRS260713"}))
    assert [(r.name, r.cell) for r in s.refs] == [("CORFTETXRXS260720", "A3"), ("CORFTTDXRRS260713", "W3")]
    assert all(r.sheet == "Decision Table" for r in s.refs)


def test_labels_and_descriptions_ignored():
    s = scan([["PD TREE FOR CCC", "CCC- POS Conservative", "APPROVE", 8000, 0.005]])
    assert s.refs == [] and s.findings == []


def test_underscored_17_char_header_not_flagged():
    s = scan([["TU_VANT_MIGR_12MO"]])
    assert s.refs == [] and s.findings == []


def test_sixteen_char_name_is_suspect():
    f = scan([["CORFTETXRXS26072"]]).findings
    assert len(f) == 1 and f[0].check == "Malformed tree name" and f[0].cell == "A1"
    assert f[0].value == "CORFTETXRXS26072"


def test_lowercase_name_is_suspect():
    s = scan([["corftetxrxs260720"]])
    assert s.refs == [] and s.findings[0].severity is Severity.WARNING


def test_padded_name_is_found_and_warned():
    s = scan([[" CORFTETXRXS260720 "]])
    assert s.refs[0].name == "CORFTETXRXS260720"
    assert len(s.findings) == 1 and s.findings[0].check == "Hidden spaces"


def test_duplicate_name_keeps_all_locations():
    s = scan(grid({"A1": "CORFTETXRXS260720", "C5": "CORFTETXRXS260720"}))
    assert [r.cell for r in s.refs] == ["A1", "C5"]


def test_full_width_digits_are_not_a_tree_name():
    s = scan([["CORFTTDXRRS２６０７１３"]])
    assert s.refs == []
