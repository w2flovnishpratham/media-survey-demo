"""Dummy v51-shaped media pipeline. Deterministic keyword rules, no LLM, no network."""
import os
import time

DIRECTIONS = {
    "agency_to_client": "Agency feedback about client",
    "client_to_agency": "Client feedback about agency",
}
SENTIMENTS = ["positive", "negative", "mixed", "neutral"]
# Share of the simulated wait spent in each stage (sums to 1).
STAGES = {
    "load": .08, "normalize": .08, "rules": .06, "classify": .20, "themes": .14, "cuts": .10,
    "slides": .10, "workbook": .08, "quote_audit": .06, "integrity": .03, "build_decks": .07,
}


class EngineError(Exception):
    """A problem worth showing to the user."""


def stage(name):
    """Announce a genuine stage change, then add that stage's share of simulated wait."""
    print(f"##STAGE {name}", flush=True)
    time.sleep(max(0.0, float(os.environ.get("DEMO_DURATION_SECONDS", "0"))) * STAGES[name])
    if os.environ.get("DEMO_FAIL_STAGE") == name:  # QA hook
        raise EngineError(f"Forced test failure at stage '{name}'")


def run_cli(fn):
    """Run an entry point; report errors in a form the bridge can read; nonzero exit on failure."""
    import sys
    import traceback
    try:
        fn()
    except Exception as exc:
        traceback.print_exc()
        text = str(exc) if isinstance(exc, EngineError) else f"{type(exc).__name__}: {exc}"
        print("##ERROR " + " ".join(text.split()), flush=True)
        sys.exit(1)
