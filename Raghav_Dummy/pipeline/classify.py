def classify(records, rules):
    for r in records:
        pos, neg = rules["positive"].findall(r["text"]), rules["negative"].findall(r["text"])
        r["sentiment"] = "mixed" if pos and neg else "positive" if pos else "negative" if neg else "neutral"
        r["matched"] = ", ".join(pos + neg)
    return records
