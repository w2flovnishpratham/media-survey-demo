"""End-to-end tests against a real local server in short mode."""
import io
import json
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest
from openpyxl import Workbook, load_workbook
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "Raghav_Dummy" / "fixtures" / "data"


def book(rows):
    wb, out = Workbook(), io.BytesIO()
    for row in rows:
        wb.active.append(row)
    for line in wb.active.iter_rows():
        for cell in line:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # keep "=..." as typed text, not a formula
    wb.save(out)
    return out.getvalue()


class Server:
    def __init__(self, runs, **env):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = {**os.environ, "MEDIA_RUNS_DIR": str(runs), "BACKEND_PORT": str(port), "DEMO_DURATION_SECONDS": "1", "AI_ENABLED": "0", "AI_KEY": "", **env}
        self.runs = runs
        self.proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port)],
                                     cwd=ROOT / "Prems_Work" / "backend", env=env)
        self.http = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=20, trust_env=False)
        for _ in range(100):
            try:
                self.http.get("/health")
                return
            except httpx.HTTPError:
                time.sleep(.1)
        raise RuntimeError("server did not start")

    def upload(self, agency=None, client=None, name="a.xlsx"):
        return self.http.post("/api/runs", files={
            "agency_file": (name, agency or (DATA / "Agency_Comments.xlsx").read_bytes()),
            "client_file": ("c.xlsx", client or (DATA / "Client_Comments.xlsx").read_bytes())})

    def start(self, **kw):
        run_id = self.upload(**kw).json()["run_id"]
        assert self.http.post(f"/api/runs/{run_id}/start").status_code == 202
        return run_id

    def wait(self, run_id):
        for _ in range(300):
            run = self.http.get(f"/api/runs/{run_id}").json()
            if run["status"] in ("COMPLETED", "FAILED"):
                return run
            time.sleep(.1)
        raise AssertionError("run did not finish")

    def stop(self):
        self.http.close()
        self.proc.terminate()
        self.proc.wait(20)


@pytest.fixture
def serve(tmp_path):
    servers = []

    def make(**env):
        servers.append(Server(tmp_path / "runs with space", **env))
        return servers[-1]
    yield make
    for s in servers:
        if s.proc.poll() is None:
            s.stop()


def deck_text(data):
    return "\n".join(sh.text_frame.text for sl in Presentation(io.BytesIO(data)).slides for sh in sl.shapes if sh.has_text_frame)


def test_full_run_filters_and_duplicate_start(serve):
    s = serve()
    began = time.time()
    run_id = s.start()
    assert time.time() - began < 3
    assert s.http.post(f"/api/runs/{run_id}/start").status_code == 409
    assert s.http.get(f"/api/runs/{run_id}/artifacts/deck").status_code == 404
    run = s.wait(run_id)
    assert run["status"] == "COMPLETED", run["error"]
    assert run["summary"]["overall"]["total"] == 48
    text = deck_text(s.http.get(run["artifacts"][0]["url"]).content)
    source = [r[1] for n in ("Agency", "Client") for r in load_workbook(DATA / f"{n}_Comments.xlsx").active.iter_rows(min_row=2, values_only=True)]
    assert "48 comments" in text and sum(c in text for c in source) >= 8

    def listed(**q):
        return len(s.http.get("/api/runs", params=q).json())
    today = time.strftime("%Y-%m-%d")
    assert listed() == listed(status="COMPLETED") == listed(campaign="Retention") == listed(date_from=today, date_to=today) == 1
    assert listed(status="FAILED") == listed(campaign="Nope") == listed(date_to="2020-01-01") == 0
    assert listed(direction="agency_to_client") == 1 and listed(direction="client_to_agency") == 0


def test_two_runs_are_isolated_and_use_their_own_files(serve):
    s = serve()
    rows = [["Campaign", "Comment"], ["Zeta", "=1+1 is a great formula"], [None, "Zebra delay again"]]
    one, two = s.start(), s.start(agency=book(rows))
    a, b = s.wait(one), s.wait(two)
    assert (a["summary"]["overall"]["total"], b["summary"]["overall"]["total"]) == (48, 26)
    assert "Unspecified" in b["campaigns"]
    first, second = (deck_text(s.http.get(r["artifacts"][0]["url"]).content) for r in (a, b))
    assert "Zebra delay again" in second and "=1+1 is a great formula" in second and "Zebra" not in first


@pytest.mark.parametrize("bad, name, message", [
    (book([["Campaign", "Text"], ["a", "b"]]), "a.xlsx", "Campaign, Comment"),
    (book([["Campaign", "Comment"]]), "a.xlsx", "no comments"),
    (b"not excel", "a.xlsx", "could not be read"),
    (b"x", "a.csv", ".xlsx"),
    ((DATA / "Client_Comments.xlsx").read_bytes(), "a.xlsx", "same file"),
])
def test_bad_uploads(serve, bad, name, message):
    r = serve().upload(agency=bad, name=name)
    assert r.status_code == 422 and message in r.json()["detail"]


@pytest.mark.parametrize("env, message", [
    ({"DEMO_FAIL_STAGE": "themes"}, "Forced test failure"),
    ({"DEMO_FAIL_STAGE": "build_decks"}, "Forced test failure"),
    ({"DEMO_SKIP_CALLBACK": "1"}, "never sent"),
    ({"DEMO_DURATION_SECONDS": "60", "ENGINE_TIMEOUT_SECONDS": "1"}, "limit"),
])
def test_failures(serve, env, message):
    s = serve(**env)
    run = s.wait(s.start())
    assert run["status"] == "FAILED" and message in run["error"] and run["artifacts"] == []
    assert s.http.get(f"/api/runs/{run['run_id']}/artifacts/deck").status_code == 404


def test_direct_mode_without_shell_launcher(serve):
    s = serve(ENGINE_DIRECT="1")
    assert s.wait(s.start())["status"] == "COMPLETED"


def test_restart_keeps_history_and_fails_interrupted_runs(serve):
    s = serve()
    done = s.start()
    s.wait(done)
    s.stop()
    s = serve(DEMO_DURATION_SECONDS="60")
    running = s.start()
    time.sleep(1)
    s.proc.kill()
    s.proc.wait()
    s = serve()
    assert s.http.get(f"/api/runs/{done}").json()["status"] == "COMPLETED"
    run = s.http.get(f"/api/runs/{running}").json()
    assert run["status"] == "FAILED" and "server stopped" in run["error"]


def test_callback_needs_token_and_repeats_are_ignored(serve, tmp_path):
    s = serve(DEMO_DURATION_SECONDS="20")
    run_id = s.start()
    body = {"run_id": run_id, "status": "COMPLETED", "exit_code": 0, "artifacts": []}
    assert s.http.post(f"/api/internal/runs/{run_id}/callback", json=body).status_code == 403
    sys.path.insert(0, str(ROOT / "Prems_Work" / "backend"))
    from jobs_bridge import Jobs
    from storage_bridge import LocalStorage
    jobs = Jobs(tmp_path / "t.sqlite3")
    jobs.add("x", status="RUNNING")
    assert jobs.save_callback("x", {"n": 1}) and not jobs.save_callback("x", {"n": 2})
    assert jobs.get("x")["callback"] == {"n": 1}
    assert LocalStorage(s.runs).resolve(run_id, "output/../input/Agency_Comments.xlsx") is None


@pytest.fixture
def fake_ai():
    """Local stand-in for the AI service. `behave` changes how it answers."""
    state = {"behave": "good", "roles": [], "models": [], "problems": [], "auth": set()}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            role = body["response_format"]["json_schema"]["name"]
            data = json.loads(body["messages"][1]["content"])
            state["roles"].append(role)
            state["auth"].add(self.headers["Authorization"])
            state["models"].append(body["model"])
            if body["model"] == "busy-model":
                self.send_response(429)
                self.end_headers()
                return
            if body["model"] == "retired-model" or (body["model"] == "must-think" and body.get("reasoning") == {"enabled": False}):
                self.send_response(404 if body["model"] == "retired-model" else 400)
                self.end_headers()
                return
            if state["behave"] == "refused":
                self.send_response(401)
                self.end_headers()
                return
            if role == "reader":
                items = data[1:] if state["behave"] == "skips" else data
                answer = {"results": [{"id": c["id"], "sentiment": "positive" if i % 2 else "negative", "theme": "Communication"}
                                      for i, c in enumerate(items)]}
            elif role == "writer":
                first = "problems" not in data
                number = "Around 987 people were unhappy." if first or state["behave"] == "invents" else "Feedback is split."
                answer = {"summary": [number, "Clear briefs help both teams."],
                          "points": [{"kind": g["kind"], "theme": g["theme"], "text": f"AI text for {g['kind']}",
                                      "side": g["comments"][-1]["about"], "quote_id": g["comments"][-1]["id"]} for g in data["groups"]]}
                wrong = {"other side": {"side": "client"}, "unknown quote": {"quote_id": "X-9999"}}.get(state["behave"], {})
                if first:
                    answer["points"][0].update(wrong)
                    if state["behave"] == "counts people":
                        answer["summary"][0] = "In all 48 people replied."
                if state["behave"] == "counts people":
                    for p in answer["points"]:
                        p["text"] = f"The {p['side']} should share plans early."
                state["problems"] += data.get("problems", [])
                state["quote_ids"] = [p["quote_id"] for p in answer["points"]]
            else:
                answer = {"problems": []}
            text = json.dumps(answer)
            if state["behave"] == "cut off once" and state["roles"].count("writer") == 1 and role == "writer":
                text = text[:20]
            reply = json.dumps({"choices": [{"message": {"content": text}}],
                                "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state["env"] = {"AI_ENABLED": "1", "AI_KEY": "test-token", "AI_BASE_URL": f"http://127.0.0.1:{server.server_port}/v1",
                    "NO_PROXY": "127.0.0.1"}
    yield state
    server.shutdown()


def run_ai(serve, env):
    s = serve(**env)
    run = s.wait(s.start())
    assert run["status"] == "COMPLETED", run["error"]
    log = (s.runs / run["run_id"] / "logs" / "engine.log").read_text(encoding="utf-8")
    assert "test-token" not in log
    return run["summary"], deck_text(s.http.get(run["artifacts"][0]["url"]).content)


def test_ai_writer_is_corrected_and_used(serve, fake_ai):
    summary, text = run_ai(serve, fake_ai["env"])
    assert summary["method"]["mode"] == "ai" and summary["method"]["note"] is None
    assert summary["overall"]["positive"] + summary["overall"]["negative"] == summary["overall"]["total"] == 48
    assert fake_ai["roles"] == ["reader", "reader", "writer", "writer", "checker"]  # invented number sent back once
    assert "Feedback is split." in text and "AI text for opportunity" in text and "AI-assisted" in text and "987" not in text
    assert fake_ai["auth"] == {"Bearer test-token"}


def test_busy_model_switches_to_backup(serve, fake_ai):
    summary, text = run_ai(serve, {**fake_ai["env"], "AI_MODEL": "busy-model, backup-model"})
    assert summary["method"]["mode"] == "ai" and summary["method"]["model"] == "backup-model"
    assert fake_ai["models"].count("busy-model") == 1 and "AI-assisted (backup-model)" in text


@pytest.mark.parametrize("behave, problem", [("other side", "about the agency but side is client"), ("unknown quote", "id of a comment")])
def test_quotes_must_match_their_point(serve, fake_ai, behave, problem):
    fake_ai["behave"] = behave
    summary, text = run_ai(serve, fake_ai["env"])
    assert summary["method"]["note"] is None
    assert any(problem in p for p in fake_ai["problems"])
    assert "Agency: AI text for opportunity" in text
    for quote_id in fake_ai["quote_ids"]:  # last comment of each group, so not the default choice
        name = "Agency" if quote_id.startswith("A") else "Client"
        comment = load_workbook(DATA / f"{name}_Comments.xlsx").active.cell(int(quote_id[2:]), 2).value
        assert f"{quote_id} | " in text and f"\u201c{comment}\u201d" in text


def test_wording_is_cleaned(serve, fake_ai):
    fake_ai["behave"] = "counts people"
    _, text = run_ai(serve, fake_ai["env"])
    assert any("not people" in p for p in fake_ai["problems"]) and "48 people" not in text
    assert "Agency: Share plans early." in text


def test_cut_off_answer_is_asked_again(serve, fake_ai):
    fake_ai["behave"] = "cut off once"
    summary, text = run_ai(serve, fake_ai["env"])
    assert summary["method"]["note"] is None and "Feedback is split." in text


def test_retired_model_and_model_that_must_think(serve, fake_ai):
    base = fake_ai["env"]["AI_BASE_URL"].replace("/v1", "/openrouter.ai/v1")  # turns on the OpenRouter options
    summary, _ = run_ai(serve, {**fake_ai["env"], "AI_BASE_URL": base, "AI_MODEL": "retired-model,must-think"})
    assert summary["method"]["model"] == "must-think" and summary["method"]["note"] is None
    assert fake_ai["models"].count("retired-model") == 1


@pytest.mark.parametrize("behave, mode, note", [
    ("refused", "rules", "key was refused"), ("skips", "rules", "skipped some comments"), ("invents", "ai", "summary was left out")])
def test_ai_problems_fall_back(serve, fake_ai, behave, mode, note):
    fake_ai["behave"] = behave
    summary, text = run_ai(serve, fake_ai["env"])
    assert summary["method"]["mode"] == mode and note in summary["method"]["note"]
    assert "987" not in text and ("Rule-based" in text) == (mode == "rules")


def test_ai_on_without_token_or_switched_off(serve, fake_ai):
    summary, _ = run_ai(serve, {**fake_ai["env"], "AI_KEY": "", "AI_BASE_URL": ""})
    assert "no AI key" in summary["method"]["note"]
    summary, _ = run_ai(serve, {**fake_ai["env"], "AI_ENABLED": "0"})
    assert summary["method"] == {"mode": "rules", "model": None, "note": None, "tokens_in": 0, "tokens_out": 0}
    assert fake_ai["roles"] == []
