"""Test helpers: build small in-memory workbooks and SynApps rows."""
import io

import openpyxl

from reviewer import config
from reviewer.loader import SynRow


def make_workbook(sheets: dict[str, list[list]]) -> bytes:
    """Build an .xlsx in memory. Each sheet's rows start at A1; None = empty cell."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for r, row in enumerate(rows, start=1):
            for c, value in enumerate(row, start=1):
                if value is not None:
                    ws.cell(row=r, column=c, value=value)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_rows(records: list[dict[str, str]], start_row: int = 2) -> list[SynRow]:
    """SynRows with columns A-E in REQUIRED_COLUMNS order; only keys present in each record."""
    letters = {name: chr(ord("A") + i) for i, name in enumerate(config.REQUIRED_COLUMNS)}
    rows = []
    for i, record in enumerate(records):
        r = start_row + i
        rows.append(SynRow(row=r, values=dict(record),
                           cells={name: f"{letters[name]}{r}" for name in record}))
    return rows


def good_row(**overrides) -> dict[str, str]:
    """A valid LumberJack = Y record; override columns by header name."""
    row = {
        config.COL_SCORE: "0 <= ..<= 299",
        config.COL_LJ: "Y",
        config.COL_PD: "CORFTETXRXS260720",
        config.COL_TI: "CORFTTIXRXS260720",
        config.COL_DT: "CORFTTDXRRS260713",
    }
    row.update(overrides)
    return row
