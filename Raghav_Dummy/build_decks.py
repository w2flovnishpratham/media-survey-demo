"""Build Media_Report.pptx from the commentary workbook."""
import argparse
from pathlib import Path

from openpyxl import load_workbook

from pipeline import run_cli, stage
from pipeline.fill_decks import fill
from pipeline.workbook import read_sheet


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("workbook")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    stage("build_decks")
    wb = load_workbook(args.workbook)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = {r["Key"]: r["Value"] for r in read_sheet(wb, "Meta")}
    fill(out / "Media_Report.pptx", meta["period"], meta["footer"], read_sheet(wb, "Counts"), read_sheet(wb, "Points"),
         read_sheet(wb, "Quotes"), read_sheet(wb, "Narrative"))
    print("Deck written")


if __name__ == "__main__":
    run_cli(main)
