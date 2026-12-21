"""Choose slide content: headline points and verbatim quotes."""
from collections import Counter

from . import DIRECTIONS

QUOTE_LIMIT = 220
MARK = " […]"


def excerpt(comment):
    """Verbatim text; long comments become a marked verbatim opening."""
    comment = comment.strip()
    return comment if len(comment) <= QUOTE_LIMIT else comment[:QUOTE_LIMIT].rstrip() + MARK


def _points(records, wanted, kind):
    pool = [r for r in records if r["sentiment"] in wanted]
    points = []
    for theme, count in Counter(r["theme"] for r in pool).most_common(4):
        group = [r for r in pool if r["theme"] == theme]
        best = next((r for r in group if len(r["comment"]) <= QUOTE_LIMIT), group[0])
        points.append({"kind": kind, "theme": theme, "count": count, "id": best["id"],
                       "direction": best["direction"], "campaign": best["campaign"], "quote": excerpt(best["comment"])})
    return points


def choose_points(records):
    return _points(records, ("positive",), "strength") + _points(records, ("negative", "mixed"), "opportunity")


def choose_quotes(records, points):
    """One quote per sentiment and direction, avoiding quotes already used by the points."""
    used = {p["id"] for p in points}
    quotes = []
    for direction in DIRECTIONS:
        pool = [r for r in records if r["direction"] == direction]
        pool.sort(key=lambda r: (r["id"] in used, len(r["comment"]) > QUOTE_LIMIT, r["source_row"]))
        picked = []
        for sentiment in ("positive", "negative", "mixed", "neutral"):
            picked += [r for r in pool if r["sentiment"] == sentiment][:1]
        quotes += [{"id": r["id"], "direction": direction, "campaign": r["campaign"],
                    "sentiment": r["sentiment"], "quote": excerpt(r["comment"])} for r in picked]
    return quotes
