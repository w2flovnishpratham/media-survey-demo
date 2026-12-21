def tag_themes(records, rules):
    """One theme per comment: most keyword hits, ties go to config order."""
    for r in records:
        hits = {name: len(p.findall(r["text"])) for name, p in rules["themes"].items()}
        best = max(hits, key=hits.get)
        r["theme"] = best if hits[best] else rules["default_theme"]
    return records
