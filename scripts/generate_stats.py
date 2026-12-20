"""Збирає лише публічні ігрові дані OUN через офіційне API Supercell."""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from clan_roster import load_clan_tags

CLANS = load_clan_tags()
BASE = "https://api.clashofclans.com/v1/clans/"
token = os.environ.get("COC_API_TOKEN", "").strip()
if not token:
    sys.exit("Немає COC_API_TOKEN")

def top(items, key, limit):
    ranked = sorted((m for m in items if m[key] > 0), key=lambda m: -m[key])[:limit]
    return [{"name": m["name"], "clan": m["clan"], "value": m[key]} for m in ranked]


clans = {}
panel_clans = []
everyone = []
for tag in CLANS:
    req = urllib.request.Request(
        BASE + urllib.parse.quote(tag, safe=""),
        headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            d = json.load(resp)
    except urllib.error.HTTPError as error:
        # Only report recognized API reason codes, never the token or raw body.
        body_prefix = error.read(4096)
        try:
            payload = json.loads(body_prefix)
            reason = payload.get("reason") if isinstance(payload, dict) else None
        except (ValueError, UnicodeError):
            reason = None
        known = ("accessDenied", "accessDenied.invalidIp", "accessDenied.invalidToken",
                 "notFound", "requestThrottled", "inMaintenance", "unknownException")
        safe_reason = reason if isinstance(reason, str) and reason in known else "not_provided"
        sys.exit(f"Clash API: clan {tag}, HTTP {error.code}, reason={safe_reason}")
    if d.get("tag") != tag:
        sys.exit(f"Clash API returned an unexpected clan for {tag}")
    badges = d.get("badgeUrls") or {}
    clans[tag] = {
        "name": d.get("name", tag),
        "description": d.get("description", ""),
        "members": int(d.get("members", 0)),
        "level": d.get("clanLevel"),
        "points": d.get("clanPoints"),
        "warWins": d.get("warWins"),
        "warLeague": (d.get("warLeague") or {}).get("name"),
        "badge": badges.get("large") or badges.get("medium") or badges.get("small"),
    }
    # Міні-панель: лише публічні ігрові дані (без рівня ратуші)
    people = [
        {"name": " ".join(str(m.get("name", "")).split())[:40], "tag": m.get("tag", ""),
         "clan": d.get("name", tag), "donations": int(m.get("donations") or 0),
         "trophies": int(m.get("trophies") or 0), "role": m.get("role", "member")}
        for m in d.get("memberList") or []
    ]
    if not 0 < len(people) == clans[tag]["members"] <= 50:
        sys.exit(f"Clash API: the roster for {tag} is incomplete")
    everyone.extend(people)
    roles = {}
    for m in people:
        roles[m["role"]] = roles.get(m["role"], 0) + 1
    panel_clans.append({
        "tag": tag, "name": d.get("name", tag), "members": int(d.get("members", 0)),
        "donations": sum(m["donations"] for m in people),
        "warStreak": d.get("warWinStreak"), "roles": roles,
        "topDonors": top(people, "donations", 5), "topTrophies": top(people, "trophies", 5),
    })

out = {
    "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "total": sum(c["members"] for c in clans.values()),
    "clans": clans,
}


panel = {
    "updated": out["updated"],
    "donations": sum(c["donations"] for c in panel_clans),
    "topDonors": top(everyone, "donations", 10),
    "topTrophies": top(everyone, "trophies", 10),
    "clans": panel_clans,
}
from pathlib import Path
assert 0 < out["total"] <= 50 * len(CLANS)
assert len(out["clans"]) == len(panel["clans"]) == len(CLANS)
assert all(len(p["roles"]) > 0 for p in panel["clans"])
for name, data in (("stats.json", out), ("panel.json", panel)):
    temp = Path(f".{name}.new")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.chmod(0o644)
    temp.replace(name)
print("Published public clan snapshot:", out["updated"], out["total"])
