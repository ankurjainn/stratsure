from reviewer.checks.whitespace import check_whitespace
from reviewer.models import Severity
from tests.helpers import good_row, make_rows


def test_trailing_space_flagged_once_per_cell():
    f = check_whitespace(make_rows([good_row(LumberJack="Y ")]))
    assert len(f) == 1
    assert (f[0].severity, f[0].cell, f[0].column, f[0].value) == (Severity.WARNING, "B2", "LumberJack", "Y ")
    assert f[0].sheet == "SynApps MS" and f[0].check == "Hidden spaces"


def test_clean_and_blank_values_not_flagged():
    assert check_whitespace(make_rows([good_row(TrustIndex="", DecisionTable="   ")])) == []
