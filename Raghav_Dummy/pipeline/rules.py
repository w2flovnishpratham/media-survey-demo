import re
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parent.parent / "config" / "media.yaml"


def _pattern(words):
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True)) + r")\b")


def load_rules():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    return {"period": cfg["period"], "default_theme": cfg["default_theme"],
            "positive": _pattern(cfg["sentiment"]["positive"]), "negative": _pattern(cfg["sentiment"]["negative"]),
            "themes": {name: _pattern(words) for name, words in cfg["themes"].items()}}
