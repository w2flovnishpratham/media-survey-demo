from . import EngineError
from .slides import MARK
from .workbook import add_sheet, new_book


def audit(path, records, content):
    """Every quote used in the deck must be verbatim source text."""
    source = {r["id"]: r["comment"] for r in records}
    rows, bad = [], []
    for item in content["points"] + content["quotes"]:
        ok = item["quote"].removesuffix(MARK) in source.get(item["id"], "")
        rows.append([item["id"], item["quote"], source.get(item["id"]), "PASS" if ok else "FAIL"])
        if not ok:
            bad.append(item["id"])
    wb = new_book()
    add_sheet(wb, "Quote audit", ["id", "quote", "source", "result"], rows)
    wb.save(path)
    if bad:
        raise EngineError(f"Quote audit failed for {', '.join(bad)}")
