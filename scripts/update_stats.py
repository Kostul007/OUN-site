"""Download and validate the two public OUN snapshot files. No API credentials."""
from datetime import datetime, timezone
from pathlib import Path
import json
import urllib.request

BASE = "https://manager-oun.pp.ua/oun-site-data/"
CLANS = {"#2LQ0J8PYQ", "#2QYPGQ8VU", "#2YJ09URLC", "#2CPQ8CYV2"}
FILES = ("stats.json", "panel.json")


def refresh():
    raw, data = {}, {}
    for name in FILES:
        request = urllib.request.Request(BASE + name, headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=15) as response:
            raw[name] = response.read(128 * 1024 + 1)
        if len(raw[name]) > 128 * 1024:
            raise ValueError(f"{name}: oversized snapshot")
        data[name] = json.loads(raw[name])
    stats, panel = (data[name] for name in FILES)
    if stats["updated"] != panel["updated"]:
        raise ValueError("Snapshots are from different updates")
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(stats["updated"])).total_seconds()
    if not -300 <= age <= 75 * 60:
        raise ValueError("The published OUN snapshot is not fresh")
    if set(stats["clans"]) != CLANS or {row["tag"] for row in panel["clans"]} != CLANS or len(panel["clans"]) != len(CLANS):
        raise ValueError("The published clans do not match the OUN roster")
    if not 0 < stats["total"] == sum(c["members"] for c in panel["clans"]) <= 50 * len(CLANS):
        raise ValueError("The published total does not match the rows")
    if not all(isinstance(panel[key], list) for key in ("topDonors", "topTrophies")):
        raise ValueError("The published rankings are missing")
    for name in FILES:
        temp = Path(f".{name}.new")
        temp.write_bytes(raw[name])
        temp.replace(name)
    print(f"OUN snapshot verified: {stats['total']} players at {stats['updated']}")


if __name__ == "__main__":
    refresh()
