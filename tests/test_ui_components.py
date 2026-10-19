from reviewer.models import Finding, Report, Severity, TreeRef
from ui import components
from ui.rules import rules


def finding(severity, check="Score format", **kw):
    return Finding(severity, check, kw.pop("sheet", "SynApps MS"), kw.pop("message", "bad"), **kw)


# --- summary -----------------------------------------------------------------

def test_summary_lists_core_checks_as_passed_when_clean():
    rows = components.summary_rows(Report("f"))
    assert [r.check for r in rows] == ["Score format", "LumberJack = Y", "LumberJack ≠ Y",
                                       "Tree used but not defined", "Tree defined but unused", "Tree placement"]
    assert {r.result for r in rows} == {"Passed"}


def test_summary_result_follows_worst_severity():
    report = Report("f", [finding(Severity.ERROR, "Score format"), finding(Severity.WARNING, "Score format"),
                          finding(Severity.WARNING, "LumberJack ≠ Y"), finding(Severity.INFO, "Tree placement")])
    by_check = {r.check: r for r in components.summary_rows(report)}
    assert (by_check["Score format"].errors, by_check["Score format"].result) == (1, "Failed")
    assert by_check["LumberJack ≠ Y"].result == "Review"
    assert by_check["Tree placement"].result == "Note"


def test_summary_adds_other_checks_only_when_they_have_findings():
    rows = components.summary_rows(Report("f", [finding(Severity.ERROR, "Structure", message="Sheet missing")]))
    assert rows[-1].check == "Structure" and rows[-1].result == "Failed"
    assert "Hidden spaces" not in [r.check for r in rows]


def test_summary_table_shows_zero_as_dash():
    html = components.summary_table_html(Report("f"))
    assert "<table" in html and "—" in html and "Passed" in html


# --- findings ----------------------------------------------------------------

def test_findings_table_shows_location_and_escapes_values():
    html = components.findings_table_html([finding(Severity.ERROR, cell="M17", value="<script>x</script>",
                                                   message="Not found on 'Decision Table'")])
    assert "M17" in html and "SynApps MS" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "Not found on &#x27;Decision Table&#x27;" in html


def test_findings_table_empty_state():
    assert "No findings" in components.findings_table_html([])


def test_default_findings_group_is_first_non_empty():
    assert components.default_group(Report("f", [finding(Severity.WARNING)])) == Severity.WARNING
    assert components.default_group(Report("f")) == Severity.ERROR


# --- inventory ---------------------------------------------------------------

def test_inventory_groups_by_sheet_with_usage():
    report = Report("f", inventory=[TreeRef("CORFTETXRXS260720", "PD Tree", "A3"),
                                    TreeRef("CORFTTDXRRS260713", "Decision Table", "C3"),
                                    TreeRef("CORFTTDXRRS260714", "Decision Table", "H3"),
                                    TreeRef("CORFTTDXRRS260722", "Decision Table", "M3")],
                    tree_usage={"PD Tree": {"CORFTETXRXS260720": 11},
                                "Decision Table": {"CORFTTDXRRS260713": 1}})
    html = components.inventory_table_html(report)
    assert "PD Tree · 1" in html and "Decision Table · 3" in html
    assert "11 rows" in html and "1 row<" in html and "Not used" in html


def test_inventory_empty_state():
    assert "No tree names found" in components.inventory_table_html(Report("f"))


# --- verdict and stats ---------------------------------------------------------

def test_verdict_fail_and_pass():
    fail = components.verdict_html(Report("City_Furniture_1.xlsx", [finding(Severity.ERROR)]))
    assert "FAIL" in fail and "City_Furniture_1.xlsx" in fail and "1 error must be fixed" in fail
    ok = components.verdict_html(Report("a<b>.xlsx", [finding(Severity.WARNING)]))
    assert "PASS" in ok and "a&lt;b&gt;.xlsx" in ok and "1 warning to review" in ok


def test_stats_show_counts():
    html = components.stats_html(Report("f", [finding(Severity.ERROR), finding(Severity.ERROR)]))
    assert ">2<" in html and "Errors" in html and "Warnings" in html and "Info" in html


def test_results_meta_mentions_rows_and_sheets():
    meta = components.results_meta(Report("f", synapps_rows=25, tree_usage={"PD Tree": {}, "Trust Index": {}}))
    assert meta == "25 SynApps rows · 2 reference sheets"


# --- rules page ----------------------------------------------------------------

def test_rules_are_built_from_config():
    text = " ".join(f"{r.name} {r.applies_to} {r.expects}" for r in rules())
    assert "<num> <= ..<= <num>" in text
    assert "17 characters" in text and "N/A" in text
    assert "columns A–F" in text and "rows 2–5" in text
    assert {r.severity for r in rules()} >= {"Error", "Warning", "Info"}
