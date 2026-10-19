"""The Rules page content, built from reviewer/config.py so it always matches what is checked."""
from dataclasses import dataclass

from openpyxl.utils import get_column_letter

from reviewer import config


@dataclass(frozen=True)
class Rule:
    name: str
    applies_to: str
    expects: str
    severity: str  # severity when the rule is broken


def placement_text(sheet: str) -> str:
    rule = config.PLACEMENT.get(sheet, {})
    if "rows" in rule:
        low, high = rule["rows"]
        return f"rows {low}–{high}"
    if "cols" in rule:
        low, high = rule["cols"]
        return f"columns {get_column_letter(low)}–{get_column_letter(high)}"
    return "anywhere"


def rules() -> list[Rule]:
    pairs = ", ".join(f"{column} → {sheet}" for column, sheet in config.CROSSCHECK_PAIRS)
    sheets = ", ".join(sheet for _, sheet in config.CROSSCHECK_PAIRS)
    placements = "; ".join(f"{sheet}: {placement_text(sheet)}" for _, sheet in config.CROSSCHECK_PAIRS)
    tree_format = f"{config.TREE_NAME_LENGTH} characters: 11 letters/digits followed by 6 digits"
    return [
        Rule(config.CHECK_STRUCTURE, "Whole workbook",
             f"Sheets {config.SYNAPPS_SHEET}, {sheets} exist, and {config.SYNAPPS_SHEET} has the columns "
             f"{', '.join(config.REQUIRED_COLUMNS)} in a header row within the first "
             f"{config.HEADER_SEARCH_ROWS} rows.", "Error"),
        Rule(config.CHECK_SCORE, f"{config.SYNAPPS_SHEET} · {config.COL_SCORE}, every row",
             f"Exactly {config.SCORE_EXPECTED} (e.g. 0 <= ..<= 299), with the lower number ≤ the upper.", "Error"),
        Rule(config.CHECK_LJ_YES, f"{config.SYNAPPS_SHEET} · rows where {config.COL_LJ} is "
                                  f"{config.LUMBERJACK_YES}",
             f"{config.COL_TI} and {config.COL_DT} are both exactly {config.TREE_NAME_LENGTH} characters.",
             "Error"),
        Rule(config.CHECK_LJ_NO, f"{config.SYNAPPS_SHEET} · rows where {config.COL_LJ} is not "
                                 f"{config.LUMBERJACK_YES}",
             f"{config.COL_TI} and {config.COL_DT} are both {config.NA_VALUE}. A blank cell is a warning; "
             f"anything else is an error.", "Error"),
        Rule(config.CHECK_UNDEFINED, f"{config.SYNAPPS_SHEET} · rows where {config.COL_LJ} is "
                                     f"{config.LUMBERJACK_YES}",
             f"Every tree name used exists on its reference sheet ({pairs}). Names can be in any cell "
             f"of that sheet; a tree name is {tree_format}.", "Error"),
        Rule(config.CHECK_UNUSED, sheets,
             f"Every tree name defined on a reference sheet is used somewhere in {config.SYNAPPS_SHEET}.",
             "Warning"),
        Rule(config.CHECK_WHITESPACE, f"{config.SYNAPPS_SHEET} checked columns and tree names",
             "No hidden spaces before or after a value.", "Warning"),
        Rule(config.CHECK_SUSPECT, sheets,
             f"No value that looks like a mistyped tree name (letters and digits, "
             f"{config.SUSPECT_MIN_LEN}–{config.SUSPECT_MAX_LEN} characters, but not {tree_format}).",
             "Warning"),
        Rule(config.CHECK_PLACEMENT, sheets,
             f"Tree names sit where the team usually puts them ({placements}). Names elsewhere are still "
             f"used; this is only a note.", "Info"),
    ]
