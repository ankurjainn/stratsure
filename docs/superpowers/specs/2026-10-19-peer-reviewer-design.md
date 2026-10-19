# Peer Reviewer — Design Spec

**Date:** 2026-10-19
**Status:** Approved (design), pending spec review
**Reference workbook:** `CityFurniture_2482424.xlsx`

## 1. Purpose

Team members build strategy workbooks (Excel) by hand and sometimes break fixed formats or reference tree names that don't exist. This tool lets any reviewer upload a workbook and get a list of defects. It runs a fixed set of rule checks on the **SynApps MS** sheet and cross-checks tree names against the **PD Tree**, **Trust Index** and **Decision Table** sheets.

Out of scope for v1: fixing files automatically, checking any sheet other than those named here (including "SynApps MS Change"), reading `.xls` (pre-2007) files, and user accounts/history.

## 2. Users and deployment

- Used by everyone on the team, most of whom aren't developers.
- Deployment isn't decided yet. v1 runs locally (`run.bat` → `streamlit run app.py`) and is written so the same app can be hosted on a shared server later with no code changes: no local-path assumptions, and uploads are processed in memory.

## 3. Architecture

A check engine (pure Python, no UI) plus a thin Streamlit UI.

```
PeerReviewer/
├─ app.py                     # Streamlit UI
├─ reviewer/
│  ├─ __init__.py
│  ├─ config.py               # all sheet/column names, patterns, ranges, expected values
│  ├─ models.py               # Severity, Finding, TreeRef, Report
│  ├─ loader.py               # open workbook, locate header row, read SynApps rows
│  ├─ tree_scanner.py         # scan a sheet for tree names and near-miss names
│  ├─ checks/
│  │  ├─ __init__.py
│  │  ├─ score_format.py      # Check 1
│  │  ├─ lumberjack.py        # Checks 2 & 3
│  │  └─ tree_crossref.py     # Check 4a / 4b + placement notes
│  ├─ runner.py               # run_review(file) -> Report
│  └─ report_excel.py         # Report -> .xlsx bytes
├─ tests/
├─ requirements.txt           # openpyxl, pandas, streamlit, pytest
├─ run.bat
└─ README.md
```

**Data flow:** uploaded bytes → `loader.load_workbook` → `loader.read_synapps` (rows as dicts with their Excel row numbers) and `tree_scanner.scan_sheet` for each reference sheet → each check returns `list[Finding]` → `runner` builds a `Report` → the UI renders it, and `report_excel` exports it.

Each check is a plain function: `(inputs) -> list[Finding]`. Checks never raise on bad data; they report it as findings.

## 4. Data model

```python
class Severity(Enum): ERROR, WARNING, INFO

@dataclass(frozen=True)
class Finding:
    severity: Severity
    check: str          # e.g. "Score format", "LumberJack = Y", "Tree cross-check"
    sheet: str
    cell: str | None    # e.g. "H4"; None for sheet-level findings
    row: int | None     # Excel row number
    column: str | None  # header name, e.g. "championChallengerScore"
    value: str | None   # actual value as text ("" for blank)
    expected: str | None
    message: str

@dataclass(frozen=True)
class TreeRef:
    name: str
    sheet: str
    cell: str           # e.g. "A3"

@dataclass
class Report:
    file_name: str
    findings: list[Finding]
    inventory: list[TreeRef]   # every tree name found on the reference sheets
    # derived: counts by severity, counts by check, passed = (no ERROR findings)
```

## 5. Configuration (`reviewer/config.py`)

All of these values live in `config.py`, so changing them needs no other code edits.

| Key | Value |
|---|---|
| `SYNAPPS_SHEET` | `"SynApps MS"` |
| Columns | `championChallengerScore`, `LumberJack`, `primEligibilityTree`, `TrustIndex`, `DecisionTable` |
| `SCORE_PATTERN` | `^\d+ <= \.\.<= \d+$` (e.g. `0 <= ..<= 299`) |
| `LUMBERJACK_YES` | `"Y"` |
| `NA_VALUE` | `"N/A"` |
| `TREE_NAME_LENGTH` | `17` |
| `TREE_NAME_PATTERN` | `^[A-Z0-9]{11}\d{6}$` |
| `SUSPECT_PATTERN` | letters and digits only, length 14–20, at least one letter and one digit, and not matching `TREE_NAME_PATTERN` |
| Cross-check pairs | `primEligibilityTree` ↔ `"PD Tree"`, `TrustIndex` ↔ `"Trust Index"`, `DecisionTable` ↔ `"Decision Table"` |
| Expected placement | `"Decision Table"`: rows 2–5; `"PD Tree"`, `"Trust Index"`: columns 1–6 (A–F) |
| `HEADER_SEARCH_ROWS` | `10` (the header row is searched for in the first 10 rows) |

## 6. Loading (`loader.py`)

- Open with `openpyxl.load_workbook(BytesIO, data_only=True)` so formulas give their cached values.
- If the file isn't a valid `.xlsx`/`.xlsm` (including `.xls` and password-protected files), raise `WorkbookLoadError` with a plain-English message. The UI shows it, and no report is produced.
- **Header row:** the first row among the first `HEADER_SEARCH_ROWS` rows whose cell values (trimmed) include all five configured column names. Column position doesn't matter, and header matching is case-sensitive after trimming.
- **Data rows:** every row below the header that has at least one non-blank cell in the five columns. Fully blank rows are skipped. Each row is returned as `SynRow(row: int, values: dict[str, Any])`.
- **Value normalisation:** `None` → `""`. Every other value → `str(value)`. Trimming happens inside the checks, so they can see and report surrounding whitespace.
- **Structural problems become findings, not crashes:**
  - Missing SynApps sheet: an ERROR, and all SynApps checks are skipped.
  - Header row not found, or columns missing: one ERROR naming the missing columns. The checks whose columns are present still run.
  - Missing reference sheet: an ERROR, and that pair's cross-check is skipped.

## 7. Checks

Common rule for every cell value checked: if the raw value has leading or trailing whitespace, emit a WARNING ("Hidden leading/trailing spaces"), then evaluate the trimmed value.

### Check 1 — Score format (`score_format.py`)
For each data row, `championChallengerScore`:
- Blank → ERROR "Score range is blank".
- Doesn't match `SCORE_PATTERN` → ERROR, with expected `"<num> <= ..<= <num>"`.
- Matches, but low > high → ERROR "Lower bound greater than upper bound".

### Check 2 — LumberJack = Y (`lumberjack.py`)
For rows where trimmed `LumberJack == "Y"`: `TrustIndex` and `DecisionTable` must each have trimmed length exactly 17. Otherwise ERROR "Expected 17 characters, found N" (blank counts as 0).

### Check 3 — LumberJack ≠ Y (`lumberjack.py`)
For every other row (including blank LumberJack), check `TrustIndex` and `DecisionTable`:
- Trimmed value `== "N/A"` → pass.
- Blank → WARNING "Blank; expected N/A".
- Anything else → ERROR "Expected N/A when LumberJack is not Y".

### Check 4 — Tree cross-check (`tree_crossref.py`)
**Scanning** (`tree_scanner.scan_sheet(ws)`) goes through every cell of the reference sheet:
- If the trimmed string value matches `TREE_NAME_PATTERN`, record a `TreeRef`.
- If it matches `SUSPECT_PATTERN`, raise a WARNING "Looks like a malformed tree name".
- If the same name is defined more than once on a sheet, every location is kept in the inventory. That's not reported as a defect.

**4a Used but not defined:** only rows with LumberJack = Y are considered. For each pair, collect the trimmed column values. For every distinct value not among the sheet's defined names, raise **one** ERROR per name. The cell is the first row's cell, and the message lists all rows that use it, e.g. "Not found on 'Decision Table' (used in rows 17, 18, 21)". Blank values are skipped here, because Check 2 already reports them.

**4b Defined but unused:** for each defined name on a reference sheet that doesn't appear in the paired column on **any** SynApps data row, raise a WARNING at the name's cell.

**Placement note:** a defined name outside the expected placement range raises an INFO "Outside expected rows/columns".

## 8. Expected result on CityFurniture_2482424.xlsx (golden test)

- Check 1: 0 findings (all 25 rows match).
- Check 2: 0 findings.
- Check 3: 6 WARNINGs (rows 2, 3 and 22; TrustIndex and DecisionTable blank).
- Check 4a: 9 ERRORs, all for Decision Table: `CORFTTDXRNS260723` (13), `CORFTTDXRNS260711` (14), `CORFTTDXRNS260712` (15), `CORFQTDXRRS260722` (17, 18, 21), `CORFQTDXRNS260722` (19), `CORFQTDXRNS260711` (20), `CORFETDXRRS260722` (23, 26), `CORFETDXRNS260722` (24), `CORFETDXRNS260711` (25).
- Check 4b: 0 findings.
- Placement: 3 INFOs (PD Tree names in column A: A3, A10, A17).
- Whitespace and suspect-name warnings: 0.
- Inventory: 11 names (3 PD Tree, 3 Trust Index, 5 Decision Table).
- Overall: **FAIL**.

The workbook holds client data, so it is **not committed**. The golden test reads it from the project root and is skipped if the file isn't there.

## 9. UI (`app.py`, Streamlit)

1. Title and a short explanation of what gets checked.
2. File uploader (`.xlsx`, `.xlsm`). The review runs as soon as a file is uploaded.
3. On `WorkbookLoadError`: `st.error(message)`, then stop.
4. Banner: green PASS or red FAIL, with Error/Warning/Info counts shown as metrics.
5. Summary table: one row per check, with counts by severity.
6. Findings table (pandas DataFrame), filterable by severity and by check, and sortable.
7. Expander: "Tree inventory", listing the names found on each reference sheet and their cells.
8. Download button: `<original-name>_review.xlsx`.

## 10. Excel report (`report_excel.py`)

`build_report_xlsx(report) -> bytes`, with three sheets:
- **Summary:** file name, run timestamp, PASS/FAIL, and counts per check and severity.
- **Findings:** one row per finding, with columns Severity, Check, Sheet, Cell, Row, Column, Value, Expected, Message. Rows are coloured red, amber or blue by severity, and the sheet has an autofilter and a frozen header.
- **Tree Inventory:** Sheet, Name, Cell.

## 11. Testing

- `pytest`. Each test builds a small workbook in memory with openpyxl through a helper (`tests/helpers.py: make_workbook(sheets: dict[str, list[list]]) -> bytes`).
- Unit tests per check cover pass cases, each failure type, whitespace and blank handling.
- Loader tests: header row not on row 1, columns in a different order, missing sheet, missing column, invalid file.
- Scanner tests: names found anywhere, suspect detection, and no false positive on `TU_VANT_MIGR_12MO`.
- Runner and report tests: severities are counted correctly, and the report workbook has the three sheets.
- Golden test against the CityFurniture file (section 8).

## 12. Delivery phases

1. Engine: config, models, loader, scanner, the three check modules, runner, and their tests.
2. Excel report and Streamlit UI.
3. `run.bat`, `README.md` (setup and use for teammates), then a manual run on the sample.

## 13. Future (not in v1)

- A downloadable copy of the original workbook with the failing cells highlighted and comments added.
- Bureau-aware matching (e.g. `PD TREE FOR CCC` must match the `DM_creditBureauCode = CCC` rows).
- Near-miss suggestions for undefined names.
- Shared-server deployment.
