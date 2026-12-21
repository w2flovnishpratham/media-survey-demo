"""Runs the engine as a child process and decides the final state of each run.

To use the real engine, keep this contract: same environment variables, a
"##STAGE name" line per stage, nonzero exit on failure, deck in RUN_OUTPUT.
"""
import json
import os
import secrets
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pptx import Presentation

ENGINE = Path(__file__).resolve().parents[2] / "Raghav_Dummy"
WINDOWS = os.name == "nt"


def launch_command():
    if os.environ.get("ENGINE_DIRECT") == "1":
        return [sys.executable, str(ENGINE / "run_pipeline.py")]
    if WINDOWS:
        return [str(ENGINE / "run_pipeline.bat")]
    return ["/bin/bash", str(ENGINE / "run_pipeline.sh")]


def kill_tree(proc):
    if proc.poll() is not None:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


class Engine:
    def __init__(self, jobs, storage, port, timeout):
        self.jobs, self.storage, self.port, self.timeout = jobs, storage, port, timeout
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.tokens, self.procs, self.closing = {}, {}, False

    def submit(self, run_id):
        self.pool.submit(self._run, run_id)

    def shutdown(self):
        self.closing = True
        for proc in list(self.procs.values()):
            kill_tree(proc)
        self.pool.shutdown(wait=True, cancel_futures=True)

    def token_ok(self, run_id, token):
        expected = self.tokens.get(run_id)
        return bool(expected and token and secrets.compare_digest(expected.encode(), token.encode()))

    def _run(self, run_id):
        if self.closing or not self.jobs.update(run_id, only_if=["QUEUED"], status="RUNNING", stage="starting", started_at=time.time()):
            return
        summary, artifacts, error = None, None, None
        try:
            code, error, timed_out = self._execute(run_id)
            callback = self.jobs.get(run_id)["callback"]
            if timed_out:
                error = f"The engine was stopped after the {self.timeout:.0f} second limit."
            elif code != 0:
                error = error or f"The engine stopped with exit code {code}. See logs/engine.log for this run."
            elif not callback:
                error = "The engine finished but never sent its completion callback, so the result was not accepted."
            elif callback["status"] != "COMPLETED" or callback["exit_code"] != 0:
                error = callback.get("error") or "The engine reported a failure."
            else:
                error = None
                artifacts = self._check_artifacts(run_id, callback["artifacts"])
                summary = json.loads((self.storage.run_dir(run_id) / "working" / "summary.json").read_text(encoding="utf-8"))
        except Exception as exc:
            error, artifacts = f"The result could not be accepted: {exc}", None
        finally:
            self.tokens.pop(run_id, None)
        final = {"status": "FAILED" if error else "COMPLETED", "error": error, "summary": None if error else summary,
                 "artifacts": None if error else artifacts, "finished_at": time.time()}
        try:
            self.storage.write_manifest(run_id, {"run_id": run_id, **final})
        except OSError as exc:
            final.update(status="FAILED", error=f"Could not write the run manifest: {exc}", artifacts=None, summary=None)
        self.jobs.update(run_id, only_if=["RUNNING"], **final)

    def _execute(self, run_id):
        base = self.storage.run_dir(run_id)
        self.storage.clear_results(run_id)
        token = self.tokens[run_id] = secrets.token_urlsafe(32)
        env = {**os.environ, "RUN_ID": run_id, "RUN_INPUT": str(base / "input"), "RUN_WORKING": str(base / "working"),
               "RUN_OUTPUT": str(base / "output"), "ENGINE_PYTHON": sys.executable,
               "CALLBACK_SCRIPT": str(Path(__file__).with_name("callback_bridge.py")),
               "CALLBACK_URL": f"http://127.0.0.1:{self.port}/api/internal/runs/{run_id}/callback",
               "CALLBACK_TOKEN": token, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
        env.setdefault("DEMO_DURATION_SECONDS", "120")
        proc = subprocess.Popen(launch_command(), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                start_new_session=not WINDOWS)
        self.procs[run_id] = proc
        expired = threading.Event()

        def expire():
            expired.set()
            kill_tree(proc)

        timer = threading.Timer(self.timeout, expire)
        timer.start()
        if self.closing:
            kill_tree(proc)
        error = None
        try:
            with open(base / "logs" / "engine.log", "w", encoding="utf-8") as log:
                for line in proc.stdout:
                    log.write(line)
                    log.flush()
                    if line.startswith("##STAGE "):
                        self.jobs.update(run_id, stage=line.split()[1])
                    elif line.startswith("##ERROR "):
                        error = line[8:].strip()
            return proc.wait(), error, expired.is_set()
        finally:
            timer.cancel()
            kill_tree(proc)
            self.procs.pop(run_id, None)

    def _check_artifacts(self, run_id, claimed):
        deck = next((a for a in claimed if a.get("id") == "deck"), None)
        path = deck and self.storage.resolve(run_id, deck.get("relative_path"))
        if not path:
            raise ValueError("the PPT is missing")
        if len(Presentation(str(path)).slides) == 0:
            raise ValueError("the PPT has no slides")
        relative = path.relative_to(self.storage.run_dir(run_id).resolve()).as_posix()
        return [{"id": "deck", "name": path.name, "relative_path": relative}]
