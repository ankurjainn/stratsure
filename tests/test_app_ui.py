"""End-to-end UI checks: run app.py headlessly with Streamlit's AppTest and upload files."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.helpers import make_workbook

APP = str(Path(__file__).resolve().parents[1] / "app.py")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
GOLDEN = Path(__file__).resolve().parents[1] / "CityFurniture_2482424.xlsx"


def upload(name: str, data: bytes) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.get("file_uploader")[0].set_value((name, data, XLSX)).run()
    assert not at.exception
    return at


def metrics(at: AppTest) -> dict[str, str]:
    return {m.label: m.value for m in at.metric}


def test_initial_page_asks_for_upload():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception and "Upload an .xlsx" in at.info[0].value


def test_invalid_file_shows_friendly_error():
    at = upload("broken.xlsx", b"not an excel file")
    assert "Could not open this file" in at.error[0].value
    assert len(at.metric) == 0


def test_defects_show_fail_metrics_and_download():
    hdr = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]
    data = make_workbook({
        "SynApps MS": [hdr,
                       ["0 <=..<= 299", "Y", "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260713"],
                       ["300 <= ..<= 999", "Y", "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260799"],
                       ["0 <= ..<= 999", "N/A", "CITYTETXXXB082225", None, "N/A"]],
        "PD Tree": [["PD TREE FOR CCC"], ["CORFTETXRXS260720"]],
        "Trust Index": [[None, "TRUST INDEX FOR CCC"], [None, "CORFTTIXRXS260720"]],
        "Decision Table": [[None, None, "CCC POS"], [None, None, "CORFTTDXRRS260713"]],
    })
    at = upload("UiSample.xlsx", data)
    assert at.error[0].value.startswith("FAIL")
    assert metrics(at) == {"Errors": "2", "Warnings": "1", "Info": "0"}
    assert len(at.dataframe) == 3  # summary, findings, inventory
    assert len(at.dataframe[1].value) == 4
    assert at.get("download_button")


def test_severity_filter_narrows_findings():
    hdr = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]
    data = make_workbook({"SynApps MS": [hdr, ["bad", "N/A", "X", None, None]]})
    at = upload("f.xlsx", data)
    total = len(at.dataframe[1].value)
    at.multiselect[0].set_value(["Error"]).run()
    shown = at.dataframe[1].value
    assert 0 < len(shown) < total and set(shown["Severity"]) == {"Error"}


@pytest.mark.skipif(not GOLDEN.exists(), reason="client sample workbook not present")
def test_golden_file_in_ui():
    at = upload(GOLDEN.name, GOLDEN.read_bytes())
    assert at.error[0].value.startswith("FAIL")
    assert metrics(at) == {"Errors": "9", "Warnings": "6", "Info": "0"}
    assert len(at.dataframe[2].value) == 11  # tree inventory


def test_report_xlsx_not_rebuilt_on_filter_change(monkeypatch):
    import streamlit as st

    import reviewer.report_excel as report_excel

    calls = []
    real_build = report_excel.build_report_xlsx

    def counting_build(report, run_at=None):
        calls.append(report.file_name)
        return real_build(report, run_at)

    monkeypatch.setattr(report_excel, "build_report_xlsx", counting_build)
    st.cache_data.clear()
    hdr = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]
    at = upload("cache.xlsx", make_workbook({"SynApps MS": [hdr, ["bad", "N/A", "X", None, None]]}))
    at.multiselect[0].set_value(["Error"]).run()
    at.multiselect[0].set_value(["Warning"]).run()
    assert not at.exception and calls == ["cache.xlsx"]


def test_banner_escapes_markdown_in_file_name():
    hdr = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]
    at = upload("client_data_*v2*.xlsx", make_workbook({"SynApps MS": [hdr, ["bad", "N/A", "X", None, None]]}))
    banner = at.error[0].value
    assert banner.startswith("FAIL") and r"client\_data\_\*v2\*" in banner
