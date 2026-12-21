"""Run the three engine steps, then always send the terminal callback.

run_pipeline.bat and run_pipeline.sh call this file. It can also be run directly
(ENGINE_DIRECT=1) on machines where batch files are blocked.
All values arrive through environment variables set by engine_bridge.py.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    working, output = os.environ["RUN_WORKING"], os.environ["RUN_OUTPUT"]
    commentary = str(Path(working) / "media_commentary_2026H1.xlsx")
    steps = [
        ["run_media.py", "--input-dir", os.environ["RUN_INPUT"], "--output-dir", working, "--offline"],
        ["check_integrity.py", commentary],
        ["build_decks.py", commentary, "--out", output],
    ]
    code = 1
    try:
        for step in steps:
            code = subprocess.call([sys.executable, *step], cwd=HERE)
            if code:
                break
    finally:
        if os.environ.get("CALLBACK_SCRIPT"):
            subprocess.call([sys.executable, os.environ["CALLBACK_SCRIPT"], str(code)])
    return code


if __name__ == "__main__":
    sys.exit(main())
