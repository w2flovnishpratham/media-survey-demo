"""Try one or more models on the sample comments: python launcher.py ai-check [model ...]

Uses about 5 calls per model, which cost money on paid models. The sample comments were written to
match the keyword rules, so agreement with the rules shows how well a model labels them.
"""
import os
import sys
import time
from pathlib import Path

from pipeline import agents
from pipeline.classify import classify
from pipeline.cuts import make_cuts
from pipeline.load import load
from pipeline.normalize import normalize
from pipeline.rules import load_rules
from pipeline.slides import choose_points


def main():
    rules = load_rules()
    failed = False
    for model in sys.argv[1:] or [os.environ.get("AI_MODEL", "").strip() or agents.DEFAULT_MODEL]:
        os.environ["AI_MODEL"] = model
        records = classify(normalize(load(Path(__file__).parent / "fixtures" / "data")), rules)
        expected = [r["sentiment"] for r in records]
        print(f"\n{model}")
        began, client = time.time(), None
        try:
            client = agents.Client()
            agents.read_comments(client, records, [*rules["themes"], rules["default_theme"]])
            print(f"  Reader: {sum(a == r['sentiment'] for a, r in zip(expected, records))} of {len(records)} sentiments as expected")
            draft = agents.write_narrative(client, records, make_cuts(records), choose_points(records))
            print("  Writer and checker: approved")
            for line in draft["summary"]:
                print("   -", line)
            source = {r["id"]: r["comment"] for r in records}
            for p in draft["points"]:
                print(f"   - {p['text']}\n       \"{source[p['quote_id']]}\"")
        except agents.AIError as exc:
            failed = True
            print("  FAILED:", exc)
        if client:
            print(f"  Answered by {client.model or 'no model'}: {client.calls} calls, {client.tokens_in} tokens in, {client.tokens_out} out, {time.time() - began:.0f} seconds")
    return failed


if __name__ == "__main__":
    sys.exit(main())
