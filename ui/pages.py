"""The three StratSure pages: Review, Rules and Help."""
from html import escape
from pathlib import Path

import streamlit as st

from reviewer.loader import WorkbookLoadError
from reviewer.models import Report, Severity
from reviewer.report_excel import build_report_xlsx
from reviewer.runner import run_review
from ui import components, theme
from ui.rules import rules

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
REPORT_KEY = "ss_report"  # last successful review; kept when switching pages
UPLOAD_KEY = "ss_upload"


@st.cache_data(max_entries=20, show_spinner="Checking workbook…")
def _review(data: bytes, file_name: str) -> Report:
    return run_review(data, file_name)


@st.cache_data(max_entries=20, show_spinner=False)
def _report_xlsx(report: Report) -> bytes:
    """The download file, built once per report instead of on every rerun."""
    return build_report_xlsx(report)


def _heading(title: str, subtitle: str, icon: str) -> None:
    # Static, trusted HTML with an inline SVG icon; st.html would strip the SVG.
    st.markdown(theme.section_html(title, subtitle, icon), unsafe_allow_html=True)


def _on_upload_change() -> None:
    # Removing the file (the x on the uploader) clears the result too.
    if st.session_state.get(UPLOAD_KEY) is None:
        st.session_state.pop(REPORT_KEY, None)


def review_page() -> None:
    _heading("Upload document", "Select the Excel strategy document you want to validate.",
                               theme.ICON_TABLE)
    upload = st.file_uploader("Upload your Excel file", type=["xlsx", "xlsm"], key=UPLOAD_KEY,
                              on_change=_on_upload_change, label_visibility="collapsed")

    if upload is not None:
        try:
            st.session_state[REPORT_KEY] = _review(upload.getvalue(), upload.name)
        except WorkbookLoadError as exc:
            st.session_state.pop(REPORT_KEY, None)
            st.html(f'<div class="ss-alert"><b>Could not check this file</b>{escape(str(exc))}</div>')
            return

    report: Report | None = st.session_state.get(REPORT_KEY)
    if report is None:
        return
    if upload is None:
        st.html('<div class="ss-note">Showing the last file you checked. Upload a file to check it again.</div>')

    _heading("Validation results", components.results_meta(report), theme.ICON_CHECK)
    state = "pass" if report.passed else "fail"
    with st.container(key=f"ss-verdict-{state}", horizontal=True, vertical_alignment="center"):
        st.html(components.verdict_html(report), width="stretch")
        st.download_button("Download report (.xlsx)", data=_report_xlsx(report),
                           file_name=f"{Path(report.file_name).stem}_review.xlsx", mime=XLSX_MIME)
    st.html(components.stats_html(report))
    st.html(components.summary_table_html(report))

    counts = report.counts()
    with st.container(key="ss-findings"):
        with st.container(key="ss-findings-h", horizontal=True, vertical_alignment="center"):
            group = st.segmented_control(
                "Findings", list(Severity), default=components.default_group(report), required=True,
                format_func=lambda s: f"{components.SEVERITY_PLURAL[s]}  {counts[s]}",
                label_visibility="collapsed",
            )
            st.html(f'<div class="ss-s" style="text-align:right">'
                    f'{counts[group]} {"finding" if counts[group] == 1 else "findings"}</div>')
        st.html(components.findings_table_html([f for f in report.findings if f.severity is group]))

    st.html(components.inventory_table_html(report))


def rules_page() -> None:
    _heading("Rules", "Every check StratSure runs, and what it expects.", theme.ICON_BOOK)
    body = "".join(
        f"<tr><td><b>{escape(r.name)}</b></td><td>{escape(r.applies_to)}</td><td>{escape(r.expects)}</td>"
        f'<td style="white-space:nowrap">{components._dot(components.SEVERITY_DOT[Severity(r.severity)])}'
        f"{escape(r.severity)}</td></tr>"
        for r in rules()
    )
    st.html(
        '<div class="ss-panel"><div class="ss-panel-h"><span class="ss-t">Checks</span>'
        f'<span class="ss-s">{len(rules())} rules</span></div>'
        '<table class="ss-table"><thead><tr><th style="width:20%">Check</th><th style="width:22%">Applies to</th>'
        f'<th>Expects</th><th style="width:11%">If broken</th></tr></thead><tbody>{body}</tbody></table></div>'
    )
    st.html('<div class="ss-note">These rules come from <code>reviewer/config.py</code>; '
            "change them there and this page follows.</div>")


HELP_HTML = """
<div class="ss-doc">
<h4>Running a review</h4>
<ol>
<li>On the <b>Review</b> page, drop your strategy workbook (.xlsx or .xlsm) into the upload box, or click <b>Upload</b>.</li>
<li>StratSure checks it straight away. The file is read in memory and never saved.</li>
<li>Fix what it reports in Excel, save, and upload the file again until the result is <b>PASS</b>.</li>
<li>Use <b>Download report</b> to attach the results to the peer review.</li>
</ol>
<h4>Reading the results</h4>
<ul>
<li><span class="ss-dot ss-dot-e"></span><b>Error</b> means a defect. Any error makes the review <b>FAIL</b>.</li>
<li><span class="ss-dot ss-dot-w"></span><b>Warning</b> is probably a mistake. Look at it before sign-off.</li>
<li><span class="ss-dot ss-dot-i"></span><b>Info</b> is a note only, for example a tree name outside its usual rows or columns.</li>
</ul>
<p>Every finding shows the sheet and cell (for example <code>M17 · SynApps MS</code>), the value found, and what was expected.</p>
<h4>Fixing common findings</h4>
<ul>
<li><b>Score range format is wrong</b>: type the range exactly as <code>0 &lt;= ..&lt;= 299</code>. Watch the spaces around the first <code>&lt;=</code>.</li>
<li><b>Expected 17 characters</b>: a LumberJack row needs the full TrustIndex and DecisionTable tree names.</li>
<li><b>Blank; expected N/A</b>: rows that are not LumberJack need <code>N/A</code> in TrustIndex and DecisionTable.</li>
<li><b>Not found on '…'</b>: the tree name in SynApps MS is not on its reference sheet. Check for a typo, or add the tree to that sheet.</li>
<li><b>Defined but not used</b>: a tree on a reference sheet is not used by any SynApps row. Remove it, or check the row that should use it.</li>
<li><b>Hidden leading/trailing spaces</b>: click into the cell and delete the extra spaces.</li>
<li><b>Formulas have no saved value</b>: open the file in Excel, save it, and upload it again.</li>
</ul>
<h4>Something looks wrong?</h4>
<p>If StratSure flags something you believe is correct, check the <b>Rules</b> page for what it expects, then raise it with the tool owner. Rules live in <code>reviewer/config.py</code>.</p>
</div>
"""


def help_page() -> None:
    _heading("Help", "How to run a review and act on the results.", theme.ICON_HELP)
    st.html(HELP_HTML)
