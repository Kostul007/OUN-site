"""Download and validate the two public OUN snapshot files. No API credentials."""
from datetime import datetime, timezone
from pathlib import Path
import json
import urllib.request

from clan_roster import load_clan_tags

BASE = "https://manager-oun.pp.ua/oun-site-data/"
FILES = ("stats.json", "panel.json")
RANKINGS = ("topDonors", "topTrophies")


def validate_rankings(container, names, limit):
    for key in RANKINGS:
        rows = container.get(key)
        if not isinstance(rows, list) or len(rows) > limit or any(
            not isinstance(row, dict) or not isinstance(row.get("name"), str)
            or row.get("clan") not in names
            or type(row.get("value")) is not int or row["value"] <= 0
            for row in rows
        ):
            raise ValueError("The published rankings do not match the OUN roster")
        if any(a["value"] < b["value"] for a, b in zip(rows, rows[1:])):
            raise ValueError("The published rankings are out of order")


def validate(stats, panel, clan_tags, now=None):
    if stats["updated"] != panel["updated"]:
        raise ValueError("Snapshots are from different updates")
    age = ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(stats["updated"])).total_seconds()
    if not -300 <= age <= 75 * 60:
        raise ValueError("The published OUN snapshot is not fresh")
    tags = set(clan_tags)
    entries = stats["clans"]
    rows = panel["clans"]
    if set(entries) != tags or {row["tag"] for row in rows} != tags or len(rows) != len(tags):
        raise ValueError("The published clans do not match the OUN roster")
    if any(type(row["members"]) is not int or not 1 <= row["members"] <= 50
           or row["members"] != entries[row["tag"]]["members"] for row in rows):
        raise ValueError("The published member counts do not match the rows")
    if not 0 < stats["total"] == sum(row["members"] for row in rows) <= 50 * len(tags):
        raise ValueError("The published total does not match the rows")
    if (any(type(row["donations"]) is not int or row["donations"] < 0 for row in rows)
            or panel["donations"] != sum(row["donations"] for row in rows)):
        raise ValueError("The published donations do not match the rows")
    validate_rankings(panel, {row["name"] for row in rows}, 10)
    for row in rows:
        validate_rankings(row, {row["name"]}, 5)


def refresh():
    clan_tags = load_clan_tags()
    raw, data = {}, {}
    for name in FILES:
        request = urllib.request.Request(BASE + name, headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=15) as response:
            raw[name] = response.read(128 * 1024 + 1)
        if len(raw[name]) > 128 * 1024:
            raise ValueError(f"{name}: oversized snapshot")
        data[name] = json.loads(raw[name])
    stats, panel = (data[name] for name in FILES)
    validate(stats, panel, clan_tags)
    for name in FILES:
        temp = Path(f".{name}.new")
        temp.write_bytes(raw[name])
        temp.replace(name)
    print(f"OUN snapshot verified: {stats['total']} players at {stats['updated']}")


if __name__ == "__main__":
    refresh()
