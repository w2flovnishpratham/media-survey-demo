def normalize(records):
    """Add cleaned fields. The source comment is never modified."""
    names = {}
    for r in records:
        campaign = " ".join(r["campaign_raw"].split()) or "Unspecified"
        r["campaign"] = names.setdefault(campaign.casefold(), campaign)
        r["text"] = " ".join(r["comment"].split()).lower()
    return records
