"""The one roster used by the public OUN site and its data publishers."""
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
# Git checkout: scripts/ sits below clans.json. VPS: files are installed flat.
ROSTER_PATH = (HERE.parent if HERE.name == "scripts" else HERE) / "clans.json"
TAG = re.compile(r"#[0289PYLQGRJCUV]{5,15}")


def load_clan_tags(path=None):
    rows = json.loads(Path(path or ROSTER_PATH).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("clans.json must be a non-empty array")
    tags = []
    for row in rows:
        tag = row.get("tag") if isinstance(row, dict) else None
        if not isinstance(tag, str) or not TAG.fullmatch(tag):
            raise ValueError("clans.json contains an invalid tag")
        tags.append(tag)
    if len(set(tags)) != len(tags):
        raise ValueError("clans.json contains duplicate tags")
    return tuple(tags)
