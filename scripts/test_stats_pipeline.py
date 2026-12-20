import contextlib
import copy
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote

from clan_roster import load_clan_tags
from update_stats import validate

HERE = Path(__file__).resolve().parent
TAGS = ("#2LQ0J8PYQ", "#2QYPGQ8VU", "#2CPQ8CYV2")
REMOVED = "#2YJ09URLC"


class PipelineTest(unittest.TestCase):
    def roster(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clans.json"
            path.write_text(json.dumps(rows), encoding="utf-8")
            return load_clan_tags(path)

    def test_reads_canonical_tags_in_order_and_rejects_bad_roster(self):
        self.assertEqual(self.roster([{"tag": tag, "name": "Public", "art": "", "color": "#fff"} for tag in TAGS]), TAGS)
        for rows in ([{"tag": TAGS[0]}] * 2, {"tag": TAGS[0]}, [], [{"tag": "bad"}]):
            with self.assertRaises(ValueError):
                self.roster(rows)

    def build(self):
        called = []

        def official_response(req, timeout):
            tag = unquote(req.full_url.rsplit("/", 1)[-1])
            called.append(tag)
            pos = TAGS.index(tag) + 1
            reply = {"tag": tag, "name": f"Clan {pos}", "members": 1,
                     "memberList": [{"name": f"Public {pos}", "tag": "#J2JJJ",
                                     "donations": pos * 123, "trophies": pos * 456}]}
            return io.BytesIO(json.dumps(reply).encode())

        old = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp, \
             patch("clan_roster.load_clan_tags", return_value=TAGS), \
             patch.dict(os.environ, {"COC_API_TOKEN": "fixture"}), \
             patch("urllib.request.urlopen", side_effect=official_response), \
             contextlib.redirect_stdout(io.StringIO()):
            os.chdir(tmp)
            try:
                runpy.run_path(str(HERE / "generate_stats.py"), run_name="__main__")
                stats, panel = [json.loads(Path(f).read_text(encoding="utf-8")) for f in ("stats.json", "panel.json")]
            finally:
                os.chdir(old)
        self.assertEqual(called, list(TAGS))
        return stats, panel

    def test_generation_and_validation_use_exact_roster(self):
        stats, panel = self.build()
        self.assertEqual(tuple(stats["clans"]), TAGS)
        self.assertEqual(stats["total"], 3)
        self.assertEqual(panel["donations"], 738)
        self.assertEqual([x["name"] for x in panel["topDonors"]], ["Public 3","Public 2","Public 1"])
        self.assertEqual([x["name"] for x in panel["topTrophies"]], ["Public 3","Public 2","Public 1"])
        validate(stats, panel, TAGS)

    def test_rejects_foreign_clan_wrong_donations_and_member_counts(self):
        stats, panel = self.build()
        for corrupt in ("removed_clan", "rank", "donation", "members"):
            s, p = copy.deepcopy(stats), copy.deepcopy(panel)
            if corrupt == "removed_clan":
                s["clans"][REMOVED] = next(iter(s["clans"].values()))
            elif corrupt == "rank":
                p["topDonors"][0]["clan"] = "Excluded clan"
            elif corrupt == "donation":
                p["donations"] += 1
            else:
                p["clans"][0]["members"] += 1
            with self.assertRaises(ValueError, msg=corrupt):
                validate(s, p, TAGS)


if __name__ == "__main__":
    unittest.main()
