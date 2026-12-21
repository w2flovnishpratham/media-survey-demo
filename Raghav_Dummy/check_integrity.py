"""Check that the commentary workbook is complete and its counts reconcile."""
import argparse

from openpyxl import load_workbook

from pipeline import SENTIMENTS, EngineError, run_cli, stage
from pipeline.workbook import read_sheet


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("workbook")
    args = ap.parse_args()
    stage("integrity")
    wb = load_workbook(args.workbook)
    missing = {"Meta", "Counts", "Points", "Quotes", "Narrative"} - set(wb.sheetnames)
    if missing:
        raise EngineError(f"Commentary workbook is missing sheets: {sorted(missing)}")
    counts = read_sheet(wb, "Counts")
    overall = next(c for c in counts if c["cut"] == "overall")
    for c in counts:
        if sum(c[s] for s in SENTIMENTS) != c["total"]:
            raise EngineError(f"Counts do not add up for {c['name']}")
    for cut in ("direction", "campaign"):
        if sum(c["total"] for c in counts if c["cut"] == cut) != overall["total"]:
            raise EngineError(f"{cut} totals do not match the overall total")
    print("Integrity OK")


if __name__ == "__main__":
    run_cli(main)
