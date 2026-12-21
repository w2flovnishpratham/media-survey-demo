from pathlib import Path

from openpyxl import load_workbook

from . import EngineError

FILES = {"agency_to_client": ("Agency_Comments.xlsx", "A"), "client_to_agency": ("Client_Comments.xlsx", "C")}


def load(input_dir):
    records = []
    for direction, (name, prefix) in FILES.items():
        path = Path(input_dir) / name
        if not path.is_file():
            raise EngineError(f"Missing input file {name}")
        wb = load_workbook(path, read_only=True, data_only=True)
        rows = wb.worksheets[0].iter_rows(values_only=True)
        header = [str(c).strip() for c in next(rows, ()) if c is not None]
        if header != ["Campaign", "Comment"]:
            raise EngineError(f"{name}: headers must be exactly Campaign, Comment")
        for number, row in enumerate(rows, 2):
            campaign, comment = (tuple(row) + (None, None))[:2]
            if comment is None or not str(comment).strip():
                continue
            records.append({"id": f"{prefix}-{number:04d}", "direction": direction, "source_row": number,
                            "campaign_raw": "" if campaign is None else str(campaign), "comment": str(comment)})
        wb.close()
    return records
