"""配布用データの検査。先に pipeline/open_data.py で docs/data/ を作っておく。  python -m unittest discover tests"""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
from open_data_core import inspect

SITE = "https://tofu77.github.io/semi-tech-dashboard-draft/"


def read(path):
    with open(ROOT / "data" / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class OpenData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.err, cls.t = inspect(ROOT / "docs", SITE)
        cls.signals = read("signals/signals.csv")

    def test_files_agree(self):
        self.assertEqual(self.err, [])

    def test_counts_match_ledger(self):
        ids = lambda rows, k: sorted(r[k] for r in rows)
        self.assertEqual(ids(self.t["signals"], "url"), ids(self.signals, "url"))
        self.assertEqual(len({s["url"] for s in self.t["signals"]}), len(self.signals))
        self.assertEqual({c["case_id"]: c["event"] for c in self.t["cases"]}, {c["case_id"]: c["event"] for c in read("initial/cases.csv")})
        self.assertEqual(ids(self.t["technologies"], "theme_id"), ids(read("master/big_themes.csv"), "id"))
        self.assertEqual(ids(self.t["organizations"], "player"), ids(read("master/players.csv"), "player"))

    def test_third_party_text_is_left_out(self):
        """記事の見出し、目標年の一文、資料の段落を混ぜない。"""
        for name, own in (("signals", {"url", "org", "date", "column", "article_type", "domains", "theme_ids", "subtheme", "label_source", "target_year", "target_basis"}),):
            self.assertEqual(set(self.t[name][0]), own)
        text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs/data").glob("*.json"))
        long = [s["title"] for s in self.signals if len(s["title"]) > 25] + [r["snippet"] for r in read("signals/targets_found.csv") if len(r["snippet"]) > 25]
        self.assertGreater(len(long), 1000)
        self.assertEqual([x for x in long if x in text], [])

    def test_gaps_recount(self):
        self.assertEqual(len(self.t["gaps"]), 29 * 7)
        for g in self.t["gaps"]:
            n = sum(g["theme_id"] in s["themes"].split("|") and g["domain"] in s["domain"].split("/") for s in self.signals)
            self.assertEqual(g["signal_count"], n)
            self.assertEqual(g["state"] == "not_observed", not n and not g["case_ids"])

    def test_target_year_has_a_basis(self):
        for s in self.t["signals"]:
            self.assertEqual(s["target_year"] is None, s["target_basis"] is None)
            if s["target_year"] and s["date"]:
                self.assertGreater(s["target_year"], int(s["date"][:4]))

    def test_references_resolve(self):
        themes, orgs = {t["theme_id"] for t in self.t["technologies"]}, {o["player"] for o in self.t["organizations"]}
        for r in self.t["signals"] + self.t["cases"]:
            self.assertLessEqual(set(r["theme_ids"]), themes)
        self.assertLessEqual({s["org"] for s in self.t["signals"]}, orgs)
        self.assertEqual([c["case_id"] for c in self.t["cases"] if not c["theme_ids"]], [])

    def test_reachable_by_plain_links(self):
        page = re.sub(r"<script.*?</script>", "", (ROOT / "docs/index.html").read_text(encoding="utf-8"), flags=re.S)
        self.assertIn('<a href="novelize/contents.html">事例を読む</a>', page)
        self.assertIn('<a href="data/">研究・分析用データ</a>', page)


if __name__ == "__main__":
    unittest.main()
