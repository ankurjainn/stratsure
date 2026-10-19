# Peer Reviewer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Streamlit tool where a reviewer uploads a strategy workbook and gets a PASS/FAIL report of format and tree-name defects in its "SynApps MS" sheet.

**Architecture:** The `reviewer/` package is pure Python with no UI. `loader` reads the workbook and `tree_scanner` collects tree names. Each check is a function returning `list[Finding]`, and `runner` combines them into a `Report`. `app.py` (Streamlit) and `report_excel.py` only present a `Report`.

**Tech Stack:** Python 3.13, openpyxl ≥ 3.1, pandas ≥ 2.0, streamlit ≥ 1.30, pytest ≥ 8.

**Spec:** `docs/superpowers/specs/2026-10-19-peer-reviewer-design.md`

## Global Constraints

- Every sheet/column name, pattern and range lives in `reviewer/config.py`. No other module hard-codes them.
- Score pattern: `^\d+ <= \.\.<= \d+$`. Tree name: `^[A-Z0-9]{11}\d{6}$`. TrustIndex/DecisionTable length for LumberJack = Y rows: `17`. Non-LumberJack value: `N/A`.
- Checks never raise on bad cell data; they return findings. Only an unreadable file raises (`WorkbookLoadError`).
- Values are trimmed before comparison. Leading/trailing whitespace is reported once, as a WARNING from the "Hidden spaces" check.
- Uploads are processed in memory (`bytes`) and never written to disk.
- Client workbooks are never committed (`.gitignore` already excludes `/*.xlsx`, `/*.xlsm`).
- Run tests with `python -m pytest` from `D:\PeerReviewer`.

## Review Focus

1. A score copied from email/web containing a non-breaking space (`0 <=\xa0..<= 299`). It looks identical in Excel, so the ERROR message must say it has a non-standard space character. Covered in Task 4.
2. LumberJack typed as lowercase `y`. Report an ERROR "LumberJack should be uppercase 'Y'", then treat the row as Y so it doesn't also get a pile of misleading "Expected N/A" errors. Covered in Task 5.
3. Header cells with trailing or non-breaking spaces (`"TrustIndex\xa0"`). They must still match, or every check is skipped silently. Covered in Task 2.
4. A blank row in the middle of the SynApps table. Rows after the gap must still be checked. Covered in Task 2.
5. A formula cell with no cached value (file saved by a non-Excel tool). With `data_only=True` it reads as blank and produces false errors. Report a WARNING telling the user to open and save the file in Excel. Covered in Task 2.

---

## File Map

| File | Responsibility |
|---|---|
| `requirements.txt`, `pytest.ini` | dependencies; `pythonpath = .`, `testpaths = tests` |
| `reviewer/config.py` | all constants (spec §5) and check-name labels |
| `reviewer/models.py` | `Severity`, `Finding`, `TreeRef`, `Report` |
| `reviewer/loader.py` | `WorkbookLoadError`, `load_workbook`, `SynRow`, `SynappsData`, `read_synapps` |
| `reviewer/tree_scanner.py` | `ScanResult`, `scan_sheet` |
| `reviewer/checks/whitespace.py` | `check_whitespace` |
| `reviewer/checks/score_format.py` | `check_score_format` |
| `reviewer/checks/lumberjack.py` | `check_lumberjack` |
| `reviewer/checks/tree_crossref.py` | `check_tree_crossref` |
| `reviewer/runner.py` | `run_review` |
| `reviewer/report_excel.py` | `build_report_xlsx` |
| `app.py`, `run.bat`, `README.md` | UI and teammate setup |
| `tests/helpers.py` | `make_workbook`, `make_rows`, `good_row` |

---

### Task 1: Project scaffold, config and models

**Files:**
- Create: `requirements.txt`, `pytest.ini`, `reviewer/__init__.py`, `reviewer/checks/__init__.py`, `reviewer/config.py`, `reviewer/models.py`, `tests/__init__.py`, `tests/helpers.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Produces, in `reviewer/config.py`:
  - `SYNAPPS_SHEET = "SynApps MS"`
  - `COL_SCORE = "championChallengerScore"`, `COL_LJ = "LumberJack"`, `COL_PD = "primEligibilityTree"`, `COL_TI = "TrustIndex"`, `COL_DT = "DecisionTable"`
  - `REQUIRED_COLUMNS = (COL_SCORE, COL_LJ, COL_PD, COL_TI, COL_DT)`
  - `HEADER_SEARCH_ROWS = 10`, `SCORE_PATTERN`, `TREE_NAME_PATTERN` (compiled `re.Pattern`), `TREE_NAME_LENGTH = 17`, `LUMBERJACK_YES = "Y"`, `NA_VALUE = "N/A"`
  - `SUSPECT_MIN_LEN = 14`, `SUSPECT_MAX_LEN = 20`
  - `CROSSCHECK_PAIRS = ((COL_PD, "PD Tree"), (COL_TI, "Trust Index"), (COL_DT, "Decision Table"))`
  - `PLACEMENT = {"Decision Table": {"rows": (2, 5)}, "PD Tree": {"cols": (2, 6)}, "Trust Index": {"cols": (2, 6)}}` (inclusive, 1-based)
  - check labels: `CHECK_STRUCTURE = "Structure"`, `CHECK_WHITESPACE = "Hidden spaces"`, `CHECK_SCORE = "Score format"`, `CHECK_LJ_YES = "LumberJack = Y"`, `CHECK_LJ_NO = "LumberJack ≠ Y"`, `CHECK_UNDEFINED = "Tree used but not defined"`, `CHECK_UNUSED = "Tree defined but unused"`, `CHECK_PLACEMENT = "Tree placement"`, `CHECK_SUSPECT = "Malformed tree name"`
- Produces, in `reviewer/models.py` (spec §4):
  - `Severity(Enum)` with `ERROR = "Error"`, `WARNING = "Warning"`, `INFO = "Info"`
  - frozen `Finding(severity, check, sheet, cell, row, column, value, expected, message)`; the last six fields default to `None`, except `message`, which is required. Field order: `severity, check, sheet, message, cell=None, row=None, column=None, value=None, expected=None`.
  - frozen `TreeRef(name: str, sheet: str, cell: str)`
  - `Report(file_name: str, findings: list[Finding], inventory: list[TreeRef])` with `counts() -> dict[Severity, int]` (all three keys always present), `counts_by_check() -> dict[str, dict[Severity, int]]`, and the property `passed -> bool` (True iff there are no ERROR findings)
- Produces, in `tests/helpers.py`:
  - `make_workbook(sheets: dict[str, list[list]]) -> bytes` — each list is the sheet's rows starting at A1; `None` means an empty cell.
  - `make_rows(records: list[dict[str, str]], start_row: int = 2) -> list[SynRow]` — builds `SynRow`s with cells in columns A–E in `REQUIRED_COLUMNS` order (requires Task 2; add it in Task 2).
  - `good_row(**overrides) -> dict[str, str]` — a valid LumberJack = Y record: score `"0 <= ..<= 299"`, LJ `"Y"`, PD `"CORFTETXRXS260720"`, TI `"CORFTTIXRXS260720"`, DT `"CORFTTDXRRS260713"`. Keyword names are the column constants' values.

- [ ] **Step 1: Create `requirements.txt`** (`openpyxl>=3.1`, `pandas>=2.0`, `streamlit>=1.30`, `pytest>=8`) and `pytest.ini` (`[pytest]`, `pythonpath = .`, `testpaths = tests`). Run `python -m pip install -r requirements.txt`. Expected: it finishes without errors.

- [ ] **Step 2: Write the failing tests** in `tests/test_models.py`

```python
def test_counts_include_all_severities():
    r = Report("f.xlsx", [Finding(Severity.WARNING, "X", "S", "m")], [])
    assert r.counts() == {Severity.ERROR: 0, Severity.WARNING: 1, Severity.INFO: 0}

def test_passed_false_when_any_error():
    r = Report("f.xlsx", [Finding(Severity.ERROR, "X", "S", "m"),
                          Finding(Severity.INFO, "Y", "S", "m")], [])
    assert r.passed is False

def test_passed_true_with_only_warnings_and_info():
    r = Report("f.xlsx", [Finding(Severity.WARNING, "X", "S", "m")], [])
    assert r.passed is True

def test_counts_by_check_groups_by_label():
    fs = [Finding(Severity.ERROR, "A", "S", "m"), Finding(Severity.ERROR, "A", "S", "m"),
          Finding(Severity.WARNING, "B", "S", "m")]
    assert Report("f", fs, []).counts_by_check()["A"][Severity.ERROR] == 2
    assert Report("f", fs, []).counts_by_check()["B"][Severity.ERROR] == 0

def test_make_workbook_roundtrip():
    import io, openpyxl
    data = make_workbook({"S": [["a", None], [None, "b"]]})
    ws = openpyxl.load_workbook(io.BytesIO(data))["S"]
    assert ws["A1"].value == "a" and ws["B2"].value == "b" and ws["B1"].value is None
```

- [ ] **Step 3: Run** `python -m pytest tests/test_models.py -v`. Expected: FAIL (ImportError).

- [ ] **Step 4: Implement** `config.py`, `models.py` and `make_workbook` / `good_row` in `tests/helpers.py` with the interfaces above.

- [ ] **Step 5: Run** `python -m pytest tests/test_models.py -v`. Expected: 5 passed.

- [ ] **Step 6: Commit** — `git add requirements.txt pytest.ini reviewer tests` then `git commit -m "feat: scaffold reviewer package with config and models"`

---

### Task 2: Workbook loader

**Files:**
- Create: `reviewer/loader.py`
- Modify: `tests/helpers.py` (add `make_rows`)
- Test: `tests/test_loader.py`

**Interfaces:**
- Consumes: config constants, `Finding`, `Severity` (Task 1).
- Produces:
  - `class WorkbookLoadError(Exception)`
  - `load_workbook(data: bytes) -> tuple[Workbook, Workbook]` — returns `(values_wb, formulas_wb)`: the same bytes opened with `data_only=True` and with `data_only=False`. Any exception from openpyxl (bad zip, `.xls`, encrypted) becomes `WorkbookLoadError("Could not open this file. Upload an .xlsx or .xlsm file that is not password-protected.")`.
  - frozen `SynRow(row: int, values: dict[str, str], cells: dict[str, str])` — `values` maps each *present* required column to its raw string (`None` → `""`, other → `str(v)`, **not** trimmed). `cells` maps the same keys to an address like `"H4"`.
  - `SynappsData(rows: list[SynRow], present_columns: set[str], findings: list[Finding])`
  - `read_synapps(values_wb: Workbook, formulas_wb: Workbook) -> SynappsData`

**Header detection:** in the first `HEADER_SEARCH_ROWS` rows, pick the row with the most cells whose `str(value).strip()` equals a required column name; ties go to the earliest row. With zero matches → one ERROR (`CHECK_STRUCTURE`, message "Header row not found …") and no rows. Columns still missing → one ERROR listing them. If a header name appears twice, use the first occurrence.

**Data rows:** every row after the header with at least one non-blank present column. A blank row is skipped, and reading continues after it.

**Formula check:** if `formulas_wb` has a formula (`data_type == "f"`) in a present column on a data row while `values_wb` has `None` there, add one WARNING per sheet (`CHECK_STRUCTURE`): "Some formulas have no saved value; open the file in Excel, save it, and re-upload."

- [ ] **Step 1: Write the failing tests** in `tests/test_loader.py`. Build workbooks with `make_workbook`, then call `read_synapps(*load_workbook(data))`.

```python
HDR = ["championChallengerScore", "LumberJack", "primEligibilityTree", "TrustIndex", "DecisionTable"]

def test_reads_rows_with_cells():          # header on row 1, one data row
    d = read(...); assert d.rows[0].row == 2 and d.rows[0].cells["TrustIndex"] == "D2"
    assert d.present_columns == set(HDR) and d.findings == []

def test_header_not_on_first_row():        # 2 junk rows, header on row 3
    assert read(...).rows[0].row == 4

def test_columns_in_any_order_with_extra_columns():   # extra "psccMidGroup" column first, HDR reversed
    assert read(...).rows[0].cells["championChallengerScore"] == "F2"

def test_header_with_trailing_and_nbsp_spaces_matches():   # "TrustIndex\xa0", "LumberJack "
    assert read(...).present_columns == set(HDR)

def test_blank_row_in_middle_is_skipped_not_terminating():  # rows 2, (blank 3), 4
    assert [r.row for r in read(...).rows] == [2, 4]

def test_none_becomes_empty_string_and_values_not_trimmed():
    r = read(...).rows[0]; assert r.values["TrustIndex"] == "" and r.values["LumberJack"] == "Y "

def test_missing_sheet_is_structure_error():
    d = read(make_workbook({"Other": [["x"]]}))
    assert d.rows == [] and d.findings[0].severity is Severity.ERROR and "SynApps MS" in d.findings[0].message

def test_missing_column_reported_others_present():   # header without DecisionTable
    d = read(...); assert "DecisionTable" not in d.present_columns
    assert len(d.findings) == 1 and "DecisionTable" in d.findings[0].message

def test_invalid_bytes_raise_load_error():
    with pytest.raises(WorkbookLoadError): load_workbook(b"not an excel file")

def test_formula_without_cached_value_warns():   # openpyxl-written "=A1" has no cached value
    d = read(...); assert [f.severity for f in d.findings] == [Severity.WARNING]
```

- [ ] **Step 2: Run** `python -m pytest tests/test_loader.py -v`. Expected: FAIL (ImportError).

- [ ] **Step 3: Implement** `reviewer/loader.py` with the interfaces above. Use `openpyxl.utils.get_column_letter` for the addresses in `cells`.

- [ ] **Step 4: Add** `make_rows(records, start_row=2)` to `tests/helpers.py`. It returns a `SynRow` per record, with `cells` in columns A–E in `REQUIRED_COLUMNS` order, and includes only the keys present in each record.

- [ ] **Step 5: Run** `python -m pytest tests/test_loader.py -v`. Expected: 10 passed.

- [ ] **Step 6: Commit** — `git add reviewer/loader.py tests` then `git commit -m "feat: add workbook loader with header detection"`

---

### Task 3: Tree name scanner

**Files:**
- Create: `reviewer/tree_scanner.py`
- Test: `tests/test_tree_scanner.py`

**Interfaces:**
- Consumes: `TREE_NAME_PATTERN`, `SUSPECT_MIN_LEN`, `SUSPECT_MAX_LEN`, `CHECK_SUSPECT`, `CHECK_WHITESPACE`, `TreeRef`, `Finding`.
- Produces:
  - `ScanResult(refs: list[TreeRef], findings: list[Finding])`
  - `scan_sheet(ws: Worksheet, sheet_name: str) -> ScanResult` — looks at string cells only, in row-major order.
    - Trimmed value matches `TREE_NAME_PATTERN` → add a `TreeRef`. If the raw value differs from the trimmed value, also add a WARNING with `CHECK_WHITESPACE`.
    - Otherwise, a trimmed value that is letters/digits only, length 14–20, with at least one letter and one digit → WARNING `CHECK_SUSPECT`, message "Looks like a malformed tree name (expected 17 characters: 11 letters/digits + 6 digits)".

- [ ] **Step 1: Write the failing tests**

```python
def test_finds_names_anywhere():   # "CORFTETXRXS260720" at A3, "CORFTTDXRRS260713" at W3
    assert [(r.name, r.cell) for r in scan(...).refs] == [("CORFTETXRXS260720", "A3"), ("CORFTTDXRRS260713", "W3")]

def test_labels_and_descriptions_ignored():   # "PD TREE FOR CCC", "CCC- POS Conservative", "APPROVE", 8000
    assert scan(...).refs == [] and scan(...).findings == []

def test_underscored_17_char_header_not_flagged():   # "TU_VANT_MIGR_12MO"
    assert scan(...).findings == []

def test_sixteen_char_name_is_suspect():   # "CORFTETXRXS26072"
    f = scan(...).findings; assert len(f) == 1 and f[0].check == "Malformed tree name" and f[0].cell == "A1"

def test_lowercase_name_is_suspect():   # "corftetxrxs260720"
    assert scan(...).findings[0].severity is Severity.WARNING

def test_padded_name_is_found_and_warned():   # " CORFTETXRXS260720 "
    s = scan(...); assert s.refs[0].name == "CORFTETXRXS260720" and s.findings[0].check == "Hidden spaces"

def test_duplicate_name_keeps_all_locations():
    assert [r.cell for r in scan(...).refs] == ["A1", "C5"]
```

- [ ] **Step 2: Run** `python -m pytest tests/test_tree_scanner.py -v`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement** `scan_sheet` as specified.
- [ ] **Step 4: Run** `python -m pytest tests/test_tree_scanner.py -v`. Expected: 7 passed.
- [ ] **Step 5: Commit** — `git add reviewer/tree_scanner.py tests/test_tree_scanner.py` then `git commit -m "feat: add tree name scanner"`

---

### Task 4: Hidden-spaces and score-format checks

**Files:**
- Create: `reviewer/checks/whitespace.py`, `reviewer/checks/score_format.py`
- Test: `tests/test_whitespace.py`, `tests/test_score_format.py`

**Interfaces:**
- Consumes: `SynRow` (Task 2), `make_rows` / `good_row` (helpers), config constants.
- Produces:
  - `check_whitespace(rows: list[SynRow]) -> list[Finding]` — for every value in `row.values` where `v != v.strip()` and `v.strip() != ""`: WARNING `CHECK_WHITESPACE` on `SYNAPPS_SHEET`, with that cell, row, column and `value=v`, message "Hidden leading/trailing spaces". Whitespace-only values are blank, not hidden spaces.
  - `check_score_format(rows: list[SynRow]) -> list[Finding]` — uses the trimmed `COL_SCORE` value, and every finding is an ERROR with `CHECK_SCORE` and `expected="<num> <= ..<= <num>"`:
    - blank → "Score range is blank"
    - no pattern match → "Score range format is wrong". If the value contains a whitespace character other than `" "` (e.g. `\xa0`, `\t`), append " (contains a non-standard space character)".
    - match but low > high → "Lower bound greater than upper bound"

- [ ] **Step 1: Write the failing tests**

```python
# test_whitespace.py
def test_trailing_space_flagged_once_per_cell():
    f = check_whitespace(make_rows([good_row(LumberJack="Y ")]))
    assert len(f) == 1 and f[0].cell == "B2" and f[0].value == "Y "
def test_clean_and_blank_values_not_flagged():
    assert check_whitespace(make_rows([good_row(TrustIndex="")])) == []

# test_score_format.py
@pytest.mark.parametrize("v", ["0 <= ..<= 299", "300 <= ..<= 999", "0 <= ..<= 0"])
def test_valid(v): assert check_score_format(make_rows([good_row(championChallengerScore=v)])) == []

@pytest.mark.parametrize("v", ["0 <=..<= 299", "0<= ..<= 299", "0 <= .. <= 299", "0 <= ..<=", "<= ..<= 299", "0 - 299"])
def test_malformed(v):
    f = check_score_format(make_rows([good_row(championChallengerScore=v)]))
    assert len(f) == 1 and f[0].severity is Severity.ERROR and f[0].cell == "A2"

def test_blank(): assert "blank" in check_score_format(make_rows([good_row(championChallengerScore="")]))[0].message
def test_low_greater_than_high(): assert "greater" in check_score_format(make_rows([good_row(championChallengerScore="300 <= ..<= 299")]))[0].message
def test_padded_value_passes_format(): assert check_score_format(make_rows([good_row(championChallengerScore=" 0 <= ..<= 299 ")])) == []
def test_nbsp_explained():
    f = check_score_format(make_rows([good_row(championChallengerScore="0 <=\xa0..<= 299")]))
    assert "non-standard space" in f[0].message
```

- [ ] **Step 2: Run** `python -m pytest tests/test_whitespace.py tests/test_score_format.py -v`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement** both checks as specified.
- [ ] **Step 4: Run** the same command. Expected: 15 passed.
- [ ] **Step 5: Commit** — `git add reviewer/checks tests` then `git commit -m "feat: add hidden-spaces and score format checks"`

---

### Task 5: LumberJack checks

**Files:**
- Create: `reviewer/checks/lumberjack.py`
- Test: `tests/test_lumberjack.py`

**Interfaces:**
- Consumes: `SynRow`, helpers, config.
- Produces: `check_lumberjack(rows: list[SynRow]) -> list[Finding]`, plus `is_lumberjack(row: SynRow) -> bool` (trimmed LJ value `.upper() == "Y"`), which Task 6 reuses.
  - Trimmed LJ `.upper() == "Y"` but not exactly `"Y"` → ERROR `CHECK_LJ_YES` on the LJ cell, "LumberJack should be uppercase 'Y'". The row is still treated as Y.
  - Y rows: for each of TI and DT, if `len(trimmed) != TREE_NAME_LENGTH` → ERROR `CHECK_LJ_YES`, `expected="17 characters"`, message "Expected 17 characters, found N".
  - Other rows: for each of TI and DT, trimmed `== "N/A"` passes, blank → WARNING `CHECK_LJ_NO` "Blank; expected N/A", anything else → ERROR `CHECK_LJ_NO` "Expected N/A when LumberJack is not Y". `expected="N/A"`.
  - If TI or DT isn't present in a row's `values` (column missing), skip that column.

- [ ] **Step 1: Write the failing tests**

```python
def test_y_row_with_17_chars_passes(): assert check_lumberjack(make_rows([good_row()])) == []
def test_y_row_short_trust_index():
    f = check_lumberjack(make_rows([good_row(TrustIndex="CORFTTIXRXS26072")]))
    assert len(f) == 1 and f[0].cell == "D2" and "found 16" in f[0].message
def test_y_row_blank_decision_table_is_error_length_0():
    assert "found 0" in check_lumberjack(make_rows([good_row(DecisionTable="")]))[0].message
def test_y_row_na_is_error(): assert check_lumberjack(make_rows([good_row(TrustIndex="N/A")]))[0].severity is Severity.ERROR
def test_non_y_with_na_passes(): assert check_lumberjack(make_rows([good_row(LumberJack="N/A", TrustIndex="N/A", DecisionTable="N/A")])) == []
def test_non_y_blank_is_warning_per_column():
    f = check_lumberjack(make_rows([good_row(LumberJack="N/A", TrustIndex="", DecisionTable="")]))
    assert [(x.severity, x.cell) for x in f] == [(Severity.WARNING, "D2"), (Severity.WARNING, "E2")]
def test_non_y_with_tree_name_is_error(): assert check_lumberjack(make_rows([good_row(LumberJack="N", DecisionTable="N/A")]))[0].cell == "D2"
def test_blank_lumberjack_treated_as_not_y(): assert check_lumberjack(make_rows([good_row(LumberJack="", TrustIndex="N/A", DecisionTable="N/A")])) == []
def test_lowercase_y_flagged_once_and_treated_as_y():
    f = check_lumberjack(make_rows([good_row(LumberJack="y")]))
    assert len(f) == 1 and "uppercase" in f[0].message
```

- [ ] **Step 2: Run** `python -m pytest tests/test_lumberjack.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** as specified.
- [ ] **Step 4: Run** `python -m pytest tests/test_lumberjack.py -v`. Expected: 9 passed.
- [ ] **Step 5: Commit** — `git add reviewer/checks/lumberjack.py tests/test_lumberjack.py` then `git commit -m "feat: add LumberJack checks"`

---

### Task 6: Tree cross-check

**Files:**
- Create: `reviewer/checks/tree_crossref.py`
- Test: `tests/test_tree_crossref.py`

**Interfaces:**
- Consumes: `SynRow`, `TreeRef`, `is_lumberjack` (Task 5), `PLACEMENT`, config labels.
- Produces: `check_tree_crossref(rows: list[SynRow], column: str, sheet_name: str, refs: list[TreeRef]) -> list[Finding]`, where `refs` are the `TreeRef`s for `sheet_name` only.
  - **Used but not defined:** among `is_lumberjack` rows, group the non-blank trimmed `column` values by name, in first-appearance order. For each name not in `{r.name for r in refs}`: ERROR `CHECK_UNDEFINED` on `SYNAPPS_SHEET`, with the first row's cell/row, `column`, `value=name`, and the message `"Not found on '{sheet_name}' (used in rows 17, 18, 21)"`.
  - **Defined but unused:** for each ref whose name is not among the trimmed `column` values of **all** rows: WARNING `CHECK_UNUSED` on `sheet_name` at `ref.cell`, message `"Defined on '{sheet_name}' but not used in SynApps MS"`. Report each duplicate location separately.
  - **Placement:** for each ref outside `PLACEMENT[sheet_name]` (`"rows"` → check the ref's row; `"cols"` → check its column): INFO `CHECK_PLACEMENT` at `ref.cell`, message "Outside expected rows 2–5" or "Outside expected columns B–F". If a sheet has no entry in `PLACEMENT`, there are no placement findings.
  - Use `openpyxl.utils.cell.coordinate_from_string` / `column_index_from_string` to parse `ref.cell`.

- [ ] **Step 1: Write the failing tests**

```python
DT = "Decision Table"
def refs(*pairs): return [TreeRef(n, DT, c) for n, c in pairs]

def test_all_defined_and_used_no_findings():
    assert check_tree_crossref(make_rows([good_row()]), "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C3"))) == []
def test_undefined_name_one_error_listing_all_rows():
    rows = make_rows([good_row(DecisionTable="CORFQTDXRRS260722")] * 3, start_row=17)
    f = check_tree_crossref(rows, "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C3")))
    errs = [x for x in f if x.severity is Severity.ERROR]
    assert len(errs) == 1 and errs[0].cell == "E17" and "17, 18, 19" in errs[0].message
def test_non_lumberjack_rows_not_checked_for_undefined():
    rows = make_rows([good_row(LumberJack="N/A", primEligibilityTree="CITYTETXXXB082225")])
    assert [x for x in check_tree_crossref(rows, "primEligibilityTree", "PD Tree", [TreeRef("CORFTETXRXS260720", "PD Tree", "B3")]) if x.severity is Severity.ERROR] == []
def test_unused_definition_warns_at_its_cell():
    f = check_tree_crossref(make_rows([good_row()]), "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C3"), ("CORFTTDXRRS260799", "H3")))
    assert [(x.severity, x.cell) for x in f] == [(Severity.WARNING, "H3")]
def test_padded_value_matches_definition():
    assert check_tree_crossref(make_rows([good_row(DecisionTable=" CORFTTDXRRS260713")]), "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C3"))) == []
def test_placement_info_decision_table_row_7():
    f = check_tree_crossref(make_rows([good_row()]), "DecisionTable", DT, refs(("CORFTTDXRRS260713", "C7")))
    assert [(x.severity, x.check) for x in f] == [(Severity.INFO, "Tree placement")]
def test_placement_info_pd_tree_column_a():
    f = check_tree_crossref(make_rows([good_row()]), "primEligibilityTree", "PD Tree", [TreeRef("CORFTETXRXS260720", "PD Tree", "A3")])
    assert len(f) == 1 and f[0].severity is Severity.INFO
```

- [ ] **Step 2: Run** `python -m pytest tests/test_tree_crossref.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** as specified.
- [ ] **Step 4: Run** `python -m pytest tests/test_tree_crossref.py -v`. Expected: 7 passed.
- [ ] **Step 5: Commit** — `git add reviewer/checks/tree_crossref.py tests/test_tree_crossref.py` then `git commit -m "feat: add tree cross-check"`

---

### Task 7: Runner and golden test

**Files:**
- Create: `reviewer/runner.py`
- Test: `tests/test_runner.py`

**Interfaces:**
- Consumes: everything from Tasks 1–6.
- Produces: `run_review(data: bytes, file_name: str) -> Report` (raises `WorkbookLoadError`). Order:
  1. `load_workbook`, then `read_synapps`, adding its findings.
  2. For each reference sheet in `CROSSCHECK_PAIRS`: if it's missing → ERROR `CHECK_STRUCTURE` `"Sheet '{name}' not found"`. Otherwise `scan_sheet`, adding its findings and inventory.
  3. `check_whitespace(rows)`.
  4. `check_score_format(rows)` if `COL_SCORE` is present.
  5. `check_lumberjack(rows)` if `COL_LJ`, `COL_TI` and `COL_DT` are present.
  6. For each pair where both `COL_LJ` and the column are present and the sheet exists, `check_tree_crossref`.
  - Findings keep that order. The inventory is in `CROSSCHECK_PAIRS` order.

- [ ] **Step 1: Write the failing tests**

```python
def test_missing_reference_sheet_reported_and_others_run():   # workbook without "Trust Index"
    r = run_review(data, "x.xlsx")
    assert any(f.check == "Structure" and "Trust Index" in f.message for f in r.findings)
    assert not any(f.sheet == "Trust Index" for f in r.findings if f.check != "Structure")

def test_missing_lumberjack_column_skips_dependent_checks():   # SynApps header lacks LumberJack
    r = run_review(data, "x.xlsx")
    assert {f.check for f in r.findings} <= {"Structure", "Score format", "Hidden spaces", "Tree placement", "Malformed tree name"}

GOLDEN = Path(__file__).resolve().parents[1] / "CityFurniture_2482424.xlsx"

@pytest.mark.skipif(not GOLDEN.exists(), reason="client sample workbook not present")
def test_golden_cityfurniture():
    r = run_review(GOLDEN.read_bytes(), GOLDEN.name)
    assert r.counts() == {Severity.ERROR: 9, Severity.WARNING: 6, Severity.INFO: 3}
    assert r.passed is False and len(r.inventory) == 11
    undefined = {f.value: f.message for f in r.findings if f.check == "Tree used but not defined"}
    assert set(undefined) == {"CORFTTDXRNS260723", "CORFTTDXRNS260711", "CORFTTDXRNS260712",
        "CORFQTDXRRS260722", "CORFQTDXRNS260722", "CORFQTDXRNS260711",
        "CORFETDXRRS260722", "CORFETDXRNS260722", "CORFETDXRNS260711"}
    assert "17, 18, 21" in undefined["CORFQTDXRRS260722"]
    blanks = sorted((f.row, f.column) for f in r.findings if f.check == "LumberJack ≠ Y")
    assert blanks == [(2, "DecisionTable"), (2, "TrustIndex"), (3, "DecisionTable"), (3, "TrustIndex"), (22, "DecisionTable"), (22, "TrustIndex")]
    assert sorted(f.cell for f in r.findings if f.severity is Severity.INFO) == ["A10", "A17", "A3"]
```

- [ ] **Step 2: Run** `python -m pytest tests/test_runner.py -v`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement** `run_review`.
- [ ] **Step 4: Run** `python -m pytest -v` (full suite). Expected: all pass; the golden test runs (not skipped) on this machine.
- [ ] **Step 5: Commit** — `git add reviewer/runner.py tests/test_runner.py` then `git commit -m "feat: add review runner with golden test"`

---

### Task 8: Excel report

**Files:**
- Create: `reviewer/report_excel.py`
- Test: `tests/test_report_excel.py`

**Interfaces:**
- Consumes: `Report`, `Severity`.
- Produces: `build_report_xlsx(report: Report, run_at: datetime | None = None) -> bytes` (spec §10).
  - **Summary:** A1 `"Peer Review Report"`; rows File / Run at (`run_at or datetime.now()`, `YYYY-MM-DD HH:MM`) / Result (`PASS`/`FAIL`); then a table `Check | Error | Warning | Info` from `counts_by_check()`.
  - **Findings:** header `Severity, Check, Sheet, Cell, Row, Column, Value, Expected, Message`, one row per finding in report order. Fill colours: Error `FFC7CE`, Warning `FFEB9C`, Info `DDEBF7`. `freeze_panes = "A2"`, and an autofilter over the used range.
  - **Tree Inventory:** header `Sheet, Name, Cell`.

- [ ] **Step 1: Write the failing tests**

```python
def test_three_sheets_and_finding_rows():
    rpt = Report("f.xlsx", [Finding(Severity.ERROR, "Score format", "SynApps MS", "bad", cell="H4", row=4)],
                 [TreeRef("CORFTETXRXS260720", "PD Tree", "A3")])
    wb = openpyxl.load_workbook(io.BytesIO(build_report_xlsx(rpt, datetime(2026, 10, 19, 9, 30))))
    assert wb.sheetnames == ["Summary", "Findings", "Tree Inventory"]
    assert [c.value for c in wb["Findings"][2]][:5] == ["Error", "Score format", "SynApps MS", "H4", 4]
    assert wb["Findings"].freeze_panes == "A2" and wb["Findings"].auto_filter.ref
    assert wb["Tree Inventory"]["B2"].value == "CORFTETXRXS260720"

def test_summary_shows_fail_and_timestamp():
    ...  # same report: some cell in Summary == "FAIL" and some cell == "2026-10-19 09:30"

def test_empty_report_is_pass():
    ...  # Report("f", [], []) → a Summary cell == "PASS"; Findings has only its header row
```

- [ ] **Step 2: Run** `python -m pytest tests/test_report_excel.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `build_report_xlsx` with openpyxl (`PatternFill`, `Font(bold=True)` for headers, columns auto-widened, capped at 60 characters).
- [ ] **Step 4: Run** `python -m pytest tests/test_report_excel.py -v`. Expected: 3 passed.
- [ ] **Step 5: Commit** — `git add reviewer/report_excel.py tests/test_report_excel.py` then `git commit -m "feat: add Excel report export"`

---

### Task 9: Streamlit UI, launcher and README

**Files:**
- Create: `app.py`, `run.bat`, `README.md`
- Test: `tests/test_app.py`

**Interfaces:**
- Consumes: `run_review`, `WorkbookLoadError`, `build_report_xlsx`, `Report`, `Severity`.
- Produces:
  - `findings_dataframe(report: Report) -> pandas.DataFrame` in `app.py`, with columns `Severity, Check, Sheet, Cell, Row, Column, Value, Expected, Message`. Kept as a pure function so it can be tested.
  - The UI follows spec §9:
    - `st.set_page_config(page_title="Peer Reviewer", layout="wide")`
    - `st.file_uploader(type=["xlsx", "xlsm"])`
    - `st.error` on `WorkbookLoadError`, then `st.stop()`
    - `st.success("PASS")` / `st.error("FAIL")` and three `st.metric`s
    - a summary table from `counts_by_check()`
    - two `st.multiselect` filters (Severity, Check, defaulting to all)
    - `st.dataframe(..., hide_index=True, use_container_width=True)`
    - `st.expander("Tree inventory")`
    - `st.download_button` with file name `f"{Path(name).stem}_review.xlsx"`
  - All logic lives in `reviewer/`, and nothing is written to disk.
  - `run.bat`: `cd /d "%~dp0"` then `python -m streamlit run app.py`.
  - `README.md`: what it checks (the 5 checks in one line each), one-time setup (`python -m pip install -r requirements.txt`), how to run (double-click `run.bat`), how to read the results (Error/Warning/Info), and where to change rules (`reviewer/config.py`).

- [ ] **Step 1: Write the failing test**

```python
def test_findings_dataframe_columns_and_values():
    rpt = Report("f", [Finding(Severity.WARNING, "Hidden spaces", "SynApps MS", "m", cell="B2", row=2, column="LumberJack", value="Y ")], [])
    df = findings_dataframe(rpt)
    assert list(df.columns) == ["Severity", "Check", "Sheet", "Cell", "Row", "Column", "Value", "Expected", "Message"]
    assert df.iloc[0]["Severity"] == "Warning" and df.iloc[0]["Value"] == "Y "
```

- [ ] **Step 2: Run** `python -m pytest tests/test_app.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `app.py`, `run.bat` and `README.md`.
- [ ] **Step 4: Run** `python -m pytest -v`. Expected: full suite passes.
- [ ] **Step 5: Manual check.** Start the app (via `.claude/launch.json`, `python -m streamlit run app.py`, port 8501), upload `CityFurniture_2482424.xlsx`, and confirm:
  - FAIL, with Errors 9, Warnings 6, Info 3
  - the filters narrow the table
  - the inventory shows 11 names
  - the downloaded `CityFurniture_2482424_review.xlsx` opens with 3 sheets
  - uploading a `.txt` file renamed to `.xlsx` shows the friendly error
- [ ] **Step 6: Commit** — `git add app.py run.bat README.md tests/test_app.py` then `git commit -m "feat: add Streamlit UI, launcher and README"`
