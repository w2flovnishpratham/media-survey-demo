from . import DIRECTIONS, SENTIMENTS, EngineError


def _count(records):
    counts = {s: sum(r["sentiment"] == s for r in records) for s in SENTIMENTS}
    return {**counts, "total": len(records)}


def make_cuts(records):
    campaigns = list(dict.fromkeys(r["campaign"] for r in records))
    cuts = {
        "overall": _count(records),
        "direction": {d: _count([r for r in records if r["direction"] == d]) for d in DIRECTIONS},
        "campaign": {c: _count([r for r in records if r["campaign"] == c]) for c in campaigns},
    }
    for group in ("direction", "campaign"):
        for key, total in cuts["overall"].items():
            if sum(c[key] for c in cuts[group].values()) != total:
                raise EngineError(f"Counts do not reconcile: {group}/{key}")
    return cuts
