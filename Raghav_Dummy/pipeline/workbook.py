from openpyxl import Workbook
from openpyxl.styles import Font

from . import SENTIMENTS



def add_sheet(wb, title, header, rows):
    ws = wb.create_sheet(title)
    for r, row in enumerate([header, *rows], 1):
        for c, value in enumerate(row, 1):
            cell = ws.cell(r, c, value)
            if isinstance(value, str):
                cell.data_type = "s"  # a comment starting with "=" stays text
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "A2"
    return ws


def new_book():
    wb = Workbook()
    wb.remove(wb.active)
    return wb


def write_commentary(path, period, cuts, content, footer):
    wb = new_book()
    add_sheet(wb, "Meta", ["Key", "Value"], [["period", period], ["footer", footer]])
    count_header = [*SENTIMENTS, "total"]
    rows = [["overall", "all", *[cuts["overall"][k] for k in count_header]]]
    for group in ("direction", "campaign"):
        rows += [[group, name, *[c[k] for k in count_header]] for name, c in cuts[group].items()]
    add_sheet(wb, "Counts", ["cut", "name", *count_header], rows)
    for title, key, cols in (("Points", "points", ["kind", "theme", "count", "id", "direction", "campaign", "quote"]),
                             ("Quotes", "quotes", ["id", "direction", "campaign", "sentiment", "quote"]),
                             ("Narrative", "narrative", ["kind", "theme", "text"])):
        add_sheet(wb, title, cols, [[item[c] for c in cols] for item in content[key]])
    wb.save(path)


def write_ledger(path, records):
    cols = ["id", "direction", "source_row", "campaign_raw", "campaign", "comment", "sentiment", "matched", "theme"]
    wb = new_book()
    add_sheet(wb, "Ledger", cols, [[r[c] for c in cols] for r in records])
    wb.save(path)


def read_sheet(wb, title):
    rows = wb[title].iter_rows(values_only=True)
    header = next(rows)
    return [dict(zip(header, row)) for row in rows]
