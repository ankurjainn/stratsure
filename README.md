# StratSure

Upload a strategy workbook (.xlsx / .xlsm) and get a PASS/FAIL list of defects to fix before peer review sign-off.

## What it checks

On the **SynApps MS** sheet:

1. **Score format:** every `championChallengerScore` looks like `0 <= ..<= 299` (number, ` <= ..<= `, number) with low ≤ high.
2. **LumberJack = Y:** `TrustIndex` and `DecisionTable` are both 17 characters.
3. **LumberJack ≠ Y:** `TrustIndex` and `DecisionTable` are both `N/A` (blank is a warning).
4. **Tree names used but not defined:** on LumberJack = Y rows, `primEligibilityTree`, `TrustIndex` and `DecisionTable` must exist on the **PD Tree**, **Trust Index** and **Decision Table** sheets respectively.
5. **Tree names defined but unused:** names on those three sheets that no SynApps row uses.

Tree names can be in any cell of their sheet. The tool finds every value shaped like a tree name (17 characters: 11 letters/digits, then 6 digits).

It also warns about hidden leading/trailing spaces, values that look like a mistyped tree name, and missing sheets or columns.

## One-time setup

1. Install Python 3.11 or newer from python.org (tick "Add python.exe to PATH").
2. Open a terminal in this folder and run:

   ```bash
   python -m pip install -r requirements.txt
   ```

## Run it

Double-click **`run.bat`**. A browser tab opens at http://localhost:8501 with three pages in the top bar:

- **Review**: upload your workbook and see the results.
- **Rules**: every check StratSure runs and what it expects (built from `reviewer/config.py`).
- **Help**: how to run a review and fix common findings.

Switching to Rules or Help and back keeps your last result on screen.

Your file is checked in memory on your own machine. Nothing is saved or sent anywhere.

## Reading the results

| Severity | Meaning |
|---|---|
| **Error** | A defect. Any error makes the review **FAIL**. |
| **Warning** | Probably a mistake. Look at it before sign-off. |
| **Info** | A note only, e.g. a tree name placed outside its usual rows/columns. |

Results show a PASS/FAIL strip, Error/Warning/Info counts, a summary by check, the findings (switch between Errors, Warnings and Info), and a tree inventory showing how many SynApps rows use each tree. Each finding gives the cell and sheet (e.g. `M14 · SynApps MS`), the value found, and what was expected. **Download report** saves the same results as an Excel file with Summary, Findings and Tree Inventory sheets.

## Changing the rules

All sheet names, column names, patterns and ranges are in `reviewer/config.py`. After editing it, run the tests:

```bash
python -m pytest
```

If `CityFurniture_2482424.xlsx` is in this folder, the tests also check it against its known results. The file is never committed (see `.gitignore`).
