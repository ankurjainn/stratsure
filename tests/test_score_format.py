import pytest

from reviewer.checks.score_format import check_score_format
from reviewer.models import Severity
from tests.helpers import good_row, make_rows


def run(value):
    return check_score_format(make_rows([good_row(championChallengerScore=value)]))


@pytest.mark.parametrize("v", ["0 <= ..<= 299", "300 <= ..<= 999", "0 <= ..<= 0"])
def test_valid(v):
    assert run(v) == []


@pytest.mark.parametrize("v", ["0 <=..<= 299", "0<= ..<= 299", "0 <= .. <= 299",
                               "0 <= ..<=", "<= ..<= 299", "0 - 299",
                               "０ <= ..<= 299", "0 <= ..<= ２９９"])
def test_malformed(v):
    f = run(v)
    assert len(f) == 1 and f[0].severity is Severity.ERROR and f[0].cell == "A2"
    assert f[0].expected == "<num> <= ..<= <num>" and f[0].value == v


def test_blank():
    assert "blank" in run("")[0].message


def test_low_greater_than_high():
    assert "greater" in run("300 <= ..<= 299")[0].message


def test_padded_value_passes_format():
    assert run(" 0 <= ..<= 299 ") == []


def test_nbsp_explained():
    assert "non-standard space" in run("0 <=\xa0..<= 299")[0].message


def test_excel_error_value_gets_dedicated_message():
    f = run("#REF!")
    assert len(f) == 1 and f[0].message == "Cell contains an Excel error value"
