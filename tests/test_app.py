from app import findings_dataframe
from reviewer.models import Finding, Report, Severity


def test_findings_dataframe_columns_and_values():
    rpt = Report("f", [Finding(Severity.WARNING, "Hidden spaces", "SynApps MS", "m",
                               cell="B2", row=2, column="LumberJack", value="Y ")], [])
    df = findings_dataframe(rpt)
    assert list(df.columns) == ["Severity", "Check", "Sheet", "Cell", "Row", "Column", "Value", "Expected", "Message"]
    assert df.iloc[0]["Severity"] == "Warning" and df.iloc[0]["Value"] == "Y "


def test_findings_dataframe_empty_report_keeps_columns():
    df = findings_dataframe(Report("f", [], []))
    assert df.empty and len(df.columns) == 9
