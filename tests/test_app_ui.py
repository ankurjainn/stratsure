"""End-to-end UI checks: run app.py headlessly with Streamlit's AppTest and upload files."""
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from reviewer.models import Severity
from tests.helpers import make_workbook

APP = str(Path(__file__).resolve().parents[1] / "app.py")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
GOLDEN = Path(__file__).resolve().parents[1] / "CityFurniture_2482424.xlsx"
HDR = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]


def start() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    return at


def upload(name: str, data: bytes) -> AppTest:
    at = start()
    at.get("file_uploader")[0].set_value((name, data, XLSX)).run()
    assert not at.exception
    return at


def page_html(at: AppTest) -> str:
    return "\n".join([h.proto.body for h in at.get("html")] + [m.value for m in at.markdown])


def stat(at: AppTest, label: str) -> int:
    match = re.search(rf'{label}</div><div class="ss-stat-n">(\d+)<', page_html(at))
    assert match, f"no {label} card"
    return int(match[1])


def findings_rows(at: AppTest) -> int:
    table = next(h.proto.body for h in at.get("html")
                 if 'style="width:18%">Location' in h.proto.body or "No findings in this group" in h.proto.body)
    return table.count("<tr>") - 1  # minus the header row


def sample_workbook() -> bytes:
    return make_workbook({
        "SynApps MS": [HDR,
                       ["0 <=..<= 299", "Y", "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260713"],
                       ["300 <= ..<= 999", "Y", "CORFTETXRXS260720", "CORFTTIXRXS260720", "CORFTTDXRRS260799"],
                       ["0 <= ..<= 999", "N/A", "CITYTETXXXB082225", None, "N/A"]],
        "PD Tree": [["PD TREE FOR CCC"], ["CORFTETXRXS260720"]],
        "Trust Index": [[None, "TRUST INDEX FOR CCC"], [None, "CORFTTIXRXS260720"]],
        "Decision Table": [[None, None, "CCC POS"], [None, None, "CORFTTDXRRS260713"]],
    })


def test_initial_page_has_header_and_upload_box():
    html = page_html(start())
    assert "<b>Strat</b>Sure" in html and "Upload document" in html
    assert 'class="ss-verdict' not in html


def test_invalid_file_shows_friendly_error():
    html = page_html(upload("broken.xlsx", b"not an excel file"))
    assert "Could not check this file" in html and "Could not open this file" in html
    assert 'class="ss-verdict' not in html


def test_defects_show_fail_counts_tables_and_download():
    at = upload("Ui_Sample.xlsx", sample_workbook())
    html = page_html(at)
    assert 'ss-badge">FAIL' in html and "Ui_Sample.xlsx" in html
    assert (stat(at, "Errors"), stat(at, "Warnings"), stat(at, "Info")) == (2, 1, 0)
    assert "Summary by check" in html and "Tree inventory" in html
    assert findings_rows(at) == 2  # the Errors group is shown first
    assert at.get("download_button")


def test_switching_group_shows_warnings():
    at = upload("f.xlsx", sample_workbook())
    at.get("button_group")[0].set_value(Severity.WARNING).run()
    assert findings_rows(at) == 1
    assert "Blank; expected N/A" in page_html(at)


def test_removing_the_file_clears_the_result():
    at = upload("f.xlsx", sample_workbook())
    at.get("file_uploader")[0].set_value(None).run()
    assert 'class="ss-verdict' not in page_html(at)


def test_file_name_shown_literally_in_verdict():
    at = upload("client_data_*v2*.xlsx", sample_workbook())
    assert '<span class="ss-file">client_data_*v2*.xlsx</span>' in page_html(at)


def test_report_xlsx_not_rebuilt_on_group_change(monkeypatch):
    import streamlit as st

    import ui.pages

    calls = []
    real_build = ui.pages.build_report_xlsx

    def counting_build(report, run_at=None):
        calls.append(report.file_name)
        return real_build(report, run_at)

    monkeypatch.setattr(ui.pages, "build_report_xlsx", counting_build)
    st.cache_data.clear()
    at = upload("cache.xlsx", sample_workbook())
    at.get("button_group")[0].set_value(Severity.WARNING).run()
    at.get("button_group")[0].set_value(Severity.ERROR).run()
    assert not at.exception and calls == ["cache.xlsx"]


@pytest.mark.skipif(not GOLDEN.exists(), reason="client sample workbook not present")
def test_golden_file_in_ui():
    at = upload(GOLDEN.name, GOLDEN.read_bytes())
    assert 'ss-badge">FAIL' in page_html(at)
    assert (stat(at, "Errors"), stat(at, "Warnings"), stat(at, "Info")) == (9, 6, 0)
    assert "11 tree names found on 3 sheets" in page_html(at)
