from reviewer.checks.tree_crossref import check_tree_crossref
from reviewer.models import Severity, TreeRef
from tests.helpers import good_row, make_rows

DT = "Decision Table"


def refs(*pairs):
    return [TreeRef(n, DT, c) for n, c in pairs]


def test_all_defined_and_used_no_findings():
    assert check_tree_crossref(make_rows([good_row()]), "DecisionTable", DT,
                               refs(("CORFTTDXRRS260713", "C3"))) == []


def test_undefined_name_one_error_listing_all_rows():
    rows = make_rows([good_row(DecisionTable="CORFQTDXRRS260722")] * 3, start_row=17)
    f = check_tree_crossref(rows, "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C3")))
    errs = [x for x in f if x.severity is Severity.ERROR]
    assert len(errs) == 1 and errs[0].cell == "E17" and "17, 18, 19" in errs[0].message
    assert errs[0].sheet == "SynApps MS" and errs[0].value == "CORFQTDXRRS260722"
    assert errs[0].check == "Tree used but not defined"


def test_non_lumberjack_rows_not_checked_for_undefined():
    rows = make_rows([good_row(LumberJack="N/A", primEligibilityTree="CITYTETXXXB082225")])
    f = check_tree_crossref(rows, "primEligibilityTree", "PD Tree",
                            [TreeRef("CORFTETXRXS260720", "PD Tree", "B3")])
    assert [x for x in f if x.severity is Severity.ERROR] == []


def test_blank_value_not_reported_as_undefined():
    f = check_tree_crossref(make_rows([good_row(DecisionTable="")]), "DecisionTable", DT, [])
    assert f == []


def test_unused_definition_warns_at_its_cell():
    f = check_tree_crossref(make_rows([good_row()]), "DecisionTable", DT,
                            refs(("CORFTTDXRRS260713", "C3"), ("CORFTTDXRRS260799", "H3")))
    assert [(x.severity, x.cell, x.sheet) for x in f] == [(Severity.WARNING, "H3", DT)]


def test_padded_value_matches_definition():
    assert check_tree_crossref(make_rows([good_row(DecisionTable=" CORFTTDXRRS260713")]),
                               "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C3"))) == []


def test_placement_info_decision_table_row_7():
    f = check_tree_crossref(make_rows([good_row()]), "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C7")))
    assert [(x.severity, x.check) for x in f] == [(Severity.INFO, "Tree placement")]


def test_pd_tree_and_trust_index_column_a_is_expected():
    for sheet, column, name in (("PD Tree", "primEligibilityTree", "CORFTETXRXS260720"),
                                ("Trust Index", "TrustIndex", "CORFTTIXRXS260720")):
        f = check_tree_crossref(make_rows([good_row()]), column, sheet, [TreeRef(name, sheet, "A3")])
        assert f == []


def test_placement_info_pd_tree_column_g():
    f = check_tree_crossref(make_rows([good_row()]), "primEligibilityTree", "PD Tree",
                            [TreeRef("CORFTETXRXS260720", "PD Tree", "G3")])
    assert len(f) == 1 and f[0].severity is Severity.INFO and f[0].cell == "G3"
    assert "columns A–F" in f[0].message
