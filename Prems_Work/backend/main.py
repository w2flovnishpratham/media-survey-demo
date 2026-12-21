"""Local FastAPI service for the media survey demo. Localhost only, no authentication."""
import io
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from openpyxl import load_workbook
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from engine_bridge import Engine
from jobs_bridge import Jobs
from storage_bridge import LocalStorage

MAX_BYTES, MAX_ROWS = 10 * 1024 * 1024, 5000
Status = Literal["VALIDATED", "QUEUED", "RUNNING", "COMPLETED", "FAILED"]
Direction = Literal["agency_to_client", "client_to_agency"]

root = Path(os.environ.get("MEDIA_RUNS_DIR") or Path(__file__).resolve().parents[1] / "runs")
storage = LocalStorage(root)
jobs = Jobs(storage.root / "runs.sqlite3")
engine = Engine(jobs, storage, int(os.environ.get("BACKEND_PORT", "8000")), float(os.environ.get("ENGINE_TIMEOUT_SECONDS", "3600")))


@asynccontextmanager
async def lifespan(_):
    jobs.fail_interrupted()
    yield
    engine.shutdown()
    jobs.fail_interrupted()


app = FastAPI(title="Media Survey Demo", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


def read_upload(upload, label):
    """Return (bytes, campaigns) or raise a 422 the user can act on."""
    def reject(why):
        raise HTTPException(422, f"{label}: {why}")
    if not (upload.filename or "").lower().endswith(".xlsx"):
        reject("please choose an .xlsx file.")
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        reject("the file is larger than 10 MB.")
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        rows = wb.worksheets[0].iter_rows(values_only=True)
        header = [str(c).strip() for c in next(rows, ()) if c is not None]
        campaigns, count = {}, 0
        if header == ["Campaign", "Comment"]:
            for number, row in enumerate(rows, 1):
                if number > MAX_ROWS:
                    break
                campaign, comment = (tuple(row) + (None, None))[:2]
                if comment is not None and str(comment).strip():
                    count += 1
                    name = " ".join(str("" if campaign is None else campaign).split()) or "Unspecified"
                    campaigns.setdefault(name.casefold(), name)
            else:
                number = 0
    except Exception:
        reject("this file could not be read as an Excel workbook.")
    if header != ["Campaign", "Comment"]:
        reject(f"the first row must be exactly Campaign, Comment. Found: {', '.join(header)[:120] or 'nothing'}.")
    if number > MAX_ROWS:
        reject(f"the sheet has more than {MAX_ROWS} rows.")
    if not count:
        reject("there are no comments below the header row.")
    return data, campaigns


def view(run):
    end = run["finished_at"] or time.time()
    summary = run["summary"]
    return {
        "run_id": run["id"], "status": run["status"], "stage": run["stage"], "error": run["error"],
        "created_at": run["created_at"], "elapsed_seconds": round(end - run["started_at"], 1) if run["started_at"] else 0,
        "agency_name": run["agency_name"], "client_name": run["client_name"], "campaigns": run["campaigns"] or [],
        "summary": summary, "most_critical": most_critical(summary),
        "artifacts": [{"id": a["id"], "name": a["name"], "url": f"/api/runs/{run['id']}/artifacts/{a['id']}"}
                      for a in run["artifacts"] or []],
    }


def most_critical(summary):
    """Direction(s) with the largest share of negative comments."""
    if not summary:
        return []
    share = {d: c["negative"] / c["total"] if c["total"] else 0 for d, c in summary["direction"].items()}
    top = max(share.values())
    return [d for d, s in share.items() if s == top and s > 0]


def find(run_id):
    run = jobs.get(str(run_id))
    if not run:
        raise HTTPException(404, "Run not found.")
    return run


@app.get("/health")
def health():
    return {"status": "ok", "demo_duration_seconds": float(os.environ.get("DEMO_DURATION_SECONDS", "120"))}


@app.post("/api/runs", status_code=201)
def create_run(agency_file: UploadFile = File(), client_file: UploadFile = File()):
    agency, names_a = read_upload(agency_file, "Agency comments")
    client, names_c = read_upload(client_file, "Client comments")
    if agency == client:
        raise HTTPException(422, "The same file was chosen twice. Choose one agency file and one client file.")
    run_id = str(uuid.uuid4())
    storage.create(run_id, {"agency_file": agency, "client_file": client})
    jobs.add(run_id, agency_name=agency_file.filename, client_name=client_file.filename,
             campaigns=list({**names_c, **names_a}.values()))
    return view(find(run_id))


@app.post("/api/runs/{run_id}/start", status_code=202)
def start_run(run_id: uuid.UUID):
    find(run_id)
    if not jobs.update(str(run_id), only_if=["VALIDATED"], status="QUEUED"):
        raise HTTPException(409, "This run has already been started.")
    engine.submit(str(run_id))
    return view(find(run_id))


@app.get("/api/runs")
def list_runs(status: Status | None = None, date_from: date | None = None, date_to: date | None = None,
              campaign: str | None = None, direction: Direction | None = None):
    result = []
    for run in map(view, jobs.all()):
        day = datetime.fromtimestamp(run["created_at"]).date()
        if ((status and run["status"] != status) or (date_from and day < date_from) or (date_to and day > date_to)
                or (campaign and campaign not in run["campaigns"]) or (direction and direction not in run["most_critical"])):
            continue
        result.append(run)
    return result


@app.get("/api/runs/{run_id}")
def get_run(run_id: uuid.UUID):
    return view(find(run_id))


@app.get("/api/runs/{run_id}/artifacts/{artifact_id}")
def download(run_id: uuid.UUID, artifact_id: str):
    run = find(run_id)
    item = next((a for a in run["artifacts"] or [] if a["id"] == artifact_id), None)
    path = item and run["status"] == "COMPLETED" and storage.resolve(run_id, item["relative_path"])
    if not path:
        raise HTTPException(404, "No finished PPT for this run.")
    return FileResponse(path, filename=item["name"],
                        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")


class Artifact(BaseModel):
    id: str
    name: str
    relative_path: str


class Callback(BaseModel):
    run_id: uuid.UUID
    status: Literal["COMPLETED", "FAILED"]
    exit_code: int
    artifacts: list[Artifact] = []
    error: str | None = None


@app.post("/api/internal/runs/{run_id}/callback")
def callback(run_id: uuid.UUID, body: Callback, x_callback_token: str = Header(default="")):
    if not engine.token_ok(str(run_id), x_callback_token):
        raise HTTPException(403, "Invalid callback token.")
    if body.run_id != run_id:
        raise HTTPException(422, "Run ID mismatch.")
    return {"accepted": jobs.save_callback(str(run_id), body.model_dump(mode="json"))}
