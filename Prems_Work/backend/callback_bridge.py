"""Sends the engine's terminal callback. Launched by Raghav_Dummy/run_pipeline.py; standard library only."""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

DECK = "Media_Report.pptx"


def main():
    if os.environ.get("DEMO_SKIP_CALLBACK"):  # QA hook
        return 0
    code = int(sys.argv[1])
    deck = Path(os.environ["RUN_OUTPUT"]) / DECK
    ok = code == 0 and deck.is_file()
    body = json.dumps({
        "run_id": os.environ["RUN_ID"], "status": "COMPLETED" if ok else "FAILED", "exit_code": code,
        "artifacts": [{"id": "deck", "name": DECK, "relative_path": f"output/{DECK}"}] if ok else [],
        "error": None if ok else f"Engine exited with code {code}",
    }).encode()
    request = urllib.request.Request(os.environ["CALLBACK_URL"], body, {
        "Content-Type": "application/json", "X-Callback-Token": os.environ["CALLBACK_TOKEN"]})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never via an office proxy
    for attempt in range(3):
        try:
            with opener.open(request, timeout=10):
                return 0
        except OSError as exc:
            print(f"Callback attempt {attempt + 1} failed: {exc}", file=sys.stderr, flush=True)
            time.sleep(1)
    return 1


if __name__ == "__main__":
    sys.exit(main())
