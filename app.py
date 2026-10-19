"""Peer Reviewer: upload a strategy workbook and get a list of format and tree-name defects."""
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from reviewer.loader import WorkbookLoadError
from reviewer.models import Report, Severity
from reviewer.report_excel import FINDING_COLUMNS, build_report_xlsx
from reviewer.runner import run_review


def _escape_markdown(text: str) -> str:
    """Backslash-escape Markdown punctuation so a file name like 'a_b_c.xlsx' shows as typed."""
    return re.sub(r"([\\`*_{}\[\]<>()#+\-.!|~$:])", r"\\\1", text)


def findings_dataframe(report: Report) -> pd.DataFrame:
    rows = [[f.severity.value, f.check, f.sheet, f.cell, f.row, f.column, f.value, f.expected, f.message]
            for f in report.findings]
    df = pd.DataFrame(rows, columns=FINDING_COLUMNS)
    df["Row"] = df["Row"].astype("Int64")
    return df


@st.cache_data(max_entries=20, show_spinner="Checking workbook…")
def _review(data: bytes, file_name: str) -> Report:
    return run_review(data, file_name)


@st.cache_data(max_entries=20, show_spinner=False)
def _report_xlsx(report: Report) -> bytes:
    """The download file, built once per report instead of on every rerun (e.g. each filter change)."""
    return build_report_xlsx(report)


def _summary_frame(report: Report) -> pd.DataFrame:
    return pd.DataFrame(
        [[check, c[Severity.ERROR], c[Severity.WARNING], c[Severity.INFO]]
         for check, c in report.counts_by_check().items()],
        columns=["Check", "Error", "Warning", "Info"],
    )


def main() -> None:
    st.set_page_config(page_title="Peer Reviewer", layout="wide")
    st.title("Peer Reviewer")
    st.caption(
        "Checks the **SynApps MS** sheet: championChallengerScore format, TrustIndex / DecisionTable "
        "against the LumberJack flag, and that tree names match the **PD Tree**, **Trust Index** and "
        "**Decision Table** sheets."
    )

    upload = st.file_uploader("Upload the workbook", type=["xlsx", "xlsm"])
    if upload is None:
        st.info("Upload an .xlsx or .xlsm file to start the review.")
        return

    try:
        report = _review(upload.getvalue(), upload.name)
    except WorkbookLoadError as exc:
        st.error(str(exc))
        st.stop()

    counts = report.counts()
    shown_name = _escape_markdown(report.file_name)
    if report.passed:
        st.success(f"PASS — no errors found in {shown_name}")
    else:
        st.error(f"FAIL — {counts[Severity.ERROR]} error(s) found in {shown_name}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Errors", counts[Severity.ERROR])
    c2.metric("Warnings", counts[Severity.WARNING])
    c3.metric("Info", counts[Severity.INFO])

    if not report.findings:
        st.write("Nothing to report.")
    else:
        st.subheader("Summary by check")
        st.dataframe(_summary_frame(report), hide_index=True, width="stretch")

        st.subheader("Findings")
        df = findings_dataframe(report)
        f1, f2 = st.columns(2)
        severities = f1.multiselect("Severity", [s.value for s in Severity], default=[s.value for s in Severity])
        checks = sorted(df["Check"].unique())
        chosen_checks = f2.multiselect("Check", checks, default=checks)
        shown = df[df["Severity"].isin(severities) & df["Check"].isin(chosen_checks)]
        st.dataframe(shown, hide_index=True, width="stretch")

    with st.expander(f"Tree inventory ({len(report.inventory)} names found)"):
        st.dataframe(
            pd.DataFrame([[r.sheet, r.name, r.cell] for r in report.inventory], columns=["Sheet", "Name", "Cell"]),
            hide_index=True, width="stretch",
        )

    st.download_button(
        "Download report (.xlsx)",
        data=_report_xlsx(report),
        file_name=f"{Path(upload.name).stem}_review.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    main()
