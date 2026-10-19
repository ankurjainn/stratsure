"""All sheet names, column names, patterns and ranges the checks use.

Edit this file to change the rules; no other module hard-codes these values.
"""
import re

# --- SynApps MS sheet -------------------------------------------------------
SYNAPPS_SHEET = "SynApps MS"

COL_SCORE = "championChallengerScore"
COL_LJ = "LumberJack"
COL_PD = "primEligibilityTree"
COL_TI = "TrustIndex"
COL_DT = "DecisionTable"
REQUIRED_COLUMNS = (COL_SCORE, COL_LJ, COL_PD, COL_TI, COL_DT)

# The header row is searched for in the first N rows of the sheet.
HEADER_SEARCH_ROWS = 10

# --- Value rules --------------------------------------------------------------
# e.g. "0 <= ..<= 299". re.ASCII: \d would otherwise accept full-width digits like "０".
SCORE_PATTERN = re.compile(r"^\d+ <= \.\.<= \d+$", re.ASCII)
SCORE_EXPECTED = "<num> <= ..<= <num>"

LUMBERJACK_YES = "Y"
NA_VALUE = "N/A"
# LumberJack values that need no warning (compared after trimming). Anything else,
# e.g. "Yes", is treated as not Y and warned about on the LumberJack cell.
LUMBERJACK_KNOWN = ("Y", "y", "N", NA_VALUE, "")
TREE_NAME_LENGTH = 17

# Values Excel shows for a failed formula. A checked cell holding one gets its own error message.
EXCEL_ERRORS = frozenset({
    "#NULL!", "#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A", "#GETTING_DATA",
    "#SPILL!", "#CALC!", "#FIELD!", "#BLOCKED!", "#CONNECT!", "#BUSY!", "#UNKNOWN!",
})
EXCEL_ERROR_MESSAGE = "Cell contains an Excel error value"

# 11 uppercase letters/digits followed by 6 digits, e.g. CORFTTDXRRS260713
TREE_NAME_PATTERN = re.compile(r"^[A-Z0-9]{11}\d{6}$", re.ASCII)

# A letters/digits-only value of this length that is not a valid tree name
# is reported as a probable malformed tree name.
SUSPECT_MIN_LEN = 14
SUSPECT_MAX_LEN = 20

# --- Tree cross-check -----------------------------------------------------------
# (SynApps column, reference sheet that defines its tree names)
CROSSCHECK_PAIRS = (
    (COL_PD, "PD Tree"),
    (COL_TI, "Trust Index"),
    (COL_DT, "Decision Table"),
)

# Where tree names are expected on each reference sheet (inclusive, 1-based).
# A name found elsewhere is still used, but gets an Info note.
PLACEMENT = {
    "Decision Table": {"rows": (2, 5)},
    "PD Tree": {"cols": (1, 6)},
    "Trust Index": {"cols": (1, 6)},
}

# --- Check labels shown in the report ----------------------------------------------
CHECK_STRUCTURE = "Structure"
CHECK_WHITESPACE = "Hidden spaces"
CHECK_SCORE = "Score format"
CHECK_LJ_YES = "LumberJack = Y"
CHECK_LJ_NO = "LumberJack ≠ Y"
CHECK_UNDEFINED = "Tree used but not defined"
CHECK_UNUSED = "Tree defined but unused"
CHECK_PLACEMENT = "Tree placement"
CHECK_SUSPECT = "Malformed tree name"
