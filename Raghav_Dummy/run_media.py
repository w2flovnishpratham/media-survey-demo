"""Demo stand-in for v51 run_media.py: comments in, three internal workbooks out."""
import argparse
import json
import os
from pathlib import Path

from pipeline import EngineError, agents, run_cli, stage
from pipeline.classify import classify
from pipeline.cuts import make_cuts
from pipeline.load import load
from pipeline.normalize import normalize
from pipeline.quote_audit import audit
from pipeline.rules import load_rules
from pipeline.slides import choose_points, choose_quotes
from pipeline.themes import tag_themes
from pipeline.workbook import write_commentary, write_ledger


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--offline", action="store_true", help="required: this demo has no online mode")
    args = ap.parse_args()
    if not args.offline:
        raise EngineError("This demo engine only runs with --offline")
    if agents.enabled():
        os.environ["DEMO_DURATION_SECONDS"] = "0"  # the AI takes real time, so no simulated wait
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    stage("load"); records = load(args.input_dir)
    stage("normalize"); normalize(records)
    stage("rules"); rules = load_rules()
    client, notes = None, []
    stage("classify")
    if agents.enabled():
        try:
            client = agents.Client()
            agents.read_comments(client, records, [*rules["themes"], rules["default_theme"]])
        except agents.AIError as exc:
            client = None
            notes.append(f"AI was not used: {exc}.")
    if not client:
        classify(records, rules)
    stage("themes")
    if not client:
        tag_themes(records, rules)
    stage("cuts"); cuts = make_cuts(records)
    stage("slides"); content = {"points": choose_points(records), "narrative": []}
    if client:
        try:
            draft = agents.write_narrative(client, records, cuts, content["points"])
            content["narrative"] = [{"kind": "summary", "theme": "", "text": t} for t in draft["summary"]] + draft["points"]
            agents.use_chosen_quotes(content["points"], draft["points"], records)
        except agents.AIError as exc:
            notes.append(f"AI labelled the comments, but its summary was left out: {exc}.")
    content["quotes"] = choose_quotes(records, content["points"])
    method = {"mode": "ai" if client else "rules", "model": client.model if client else None, "note": " ".join(notes) or None,
              "tokens_in": client.tokens_in if client else 0, "tokens_out": client.tokens_out if client else 0}
    footer = "Synthetic demo data | " + (f"AI-assisted ({client.model.replace(':free', '')}), check before use" if client
                                         else "Rule-based keyword results, no LLM")
    print("Method:", json.dumps(method))
    stage("workbook")
    period = rules["period"]
    write_commentary(out / f"media_commentary_{period}.xlsx", period, cuts, content, footer)
    write_ledger(out / f"media_comment_ledger_{period}.xlsx", records)
    stage("quote_audit"); audit(out / f"media_quote_audit_{period}.xlsx", records, content)
    (out / "summary.json").write_text(json.dumps({**cuts, "method": method}), encoding="utf-8")
    print(f"Processed {len(records)} comments")


if __name__ == "__main__":
    run_cli(main)
