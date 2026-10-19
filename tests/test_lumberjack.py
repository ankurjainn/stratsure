import pytest

from reviewer.checks.lumberjack import check_lumberjack, is_lumberjack
from reviewer.models import Severity
from tests.helpers import good_row, make_rows


def run(**overrides):
    return check_lumberjack(make_rows([good_row(**overrides)]))


def test_y_row_with_17_chars_passes():
    assert run() == []


def test_y_row_short_trust_index():
    f = run(TrustIndex="CORFTTIXRXS26072")
    assert len(f) == 1 and f[0].cell == "D2" and "found 16" in f[0].message
    assert f[0].check == "LumberJack = Y" and f[0].expected == "17 characters"


def test_y_row_blank_decision_table_is_error_length_0():
    f = run(DecisionTable="")
    assert f[0].severity is Severity.ERROR and "found 0" in f[0].message


def test_y_row_na_is_error():
    assert run(TrustIndex="N/A")[0].severity is Severity.ERROR


def test_non_y_with_na_passes():
    assert run(LumberJack="N/A", TrustIndex="N/A", DecisionTable="N/A") == []


def test_non_y_blank_is_warning_per_column():
    f = run(LumberJack="N/A", TrustIndex="", DecisionTable="")
    assert [(x.severity, x.cell) for x in f] == [(Severity.WARNING, "D2"), (Severity.WARNING, "E2")]
    assert f[0].check == "LumberJack ≠ Y" and f[0].expected == "N/A"


def test_non_y_with_tree_name_is_error():
    f = run(LumberJack="N", DecisionTable="N/A")
    assert len(f) == 1 and f[0].severity is Severity.ERROR and f[0].cell == "D2"


def test_blank_lumberjack_treated_as_not_y():
    assert run(LumberJack="", TrustIndex="N/A", DecisionTable="N/A") == []


def test_lowercase_y_flagged_once_and_treated_as_y():
    f = run(LumberJack="y")
    assert len(f) == 1 and "uppercase" in f[0].message and f[0].cell == "B2"


def test_is_lumberjack_trims_and_ignores_case():
    rows = make_rows([good_row(LumberJack=" y "), good_row(LumberJack="N/A")])
    assert [is_lumberjack(r) for r in rows] == [True, False]


@pytest.mark.parametrize("value", ["Yes", "No", "NA", "n/a", "N/A."])
def test_unknown_lumberjack_value_warns_on_its_cell(value):
    f = run(LumberJack=value, TrustIndex="N/A", DecisionTable="N/A")
    assert len(f) == 1 and f[0].severity is Severity.WARNING and f[0].cell == "B2"
    assert f[0].value == value and value in f[0].message


@pytest.mark.parametrize("value", ["Y", "y", "N", "N/A", "", " N/A "])
def test_known_lumberjack_values_do_not_warn(value):
    assert not [x for x in run(LumberJack=value, TrustIndex="N/A", DecisionTable="N/A")
                if x.severity is Severity.WARNING]


@pytest.mark.parametrize("flag", ["Y", "N/A"])
@pytest.mark.parametrize("error", ["#N/A", "#REF!", "#VALUE!", "#DIV/0!", "#NAME?", "#SPILL!"])
def test_excel_error_value_gets_dedicated_error(flag, error):
    f = run(LumberJack=flag, TrustIndex=error, DecisionTable="N/A" if flag != "Y" else "CORFTTDXRRS260713")
    assert len(f) == 1 and f[0].severity is Severity.ERROR and f[0].cell == "D2"
    assert f[0].message == "Cell contains an Excel error value" and f[0].value == error


def test_excel_error_in_lumberjack_cell_is_error_not_unrecognised_warning():
    f = run(LumberJack="#N/A", TrustIndex="N/A", DecisionTable="N/A")
    assert [(x.severity, x.cell, x.message) for x in f] == [
        (Severity.ERROR, "B2", "Cell contains an Excel error value")]
