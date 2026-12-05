import tempfile
import unittest
from datetime import date
from pathlib import Path

from collectors.digest import build_notices, build_weekly
from collectors.score import build_scores
from collectors.titles import (
    is_raw_or_header_title,
    normalize_title,
    polish_titles,
    short_title,
)


class TitleTests(unittest.TestCase):
    def test_detects_table_and_header(self):
        self.assertTrue(
            is_raw_or_header_title(
                "( 11/30 現在) （隻） 年 月 日 接続水域入域 領海侵入 (接続水域入域の内数) 1 8 2 4"
            )
        )
        self.assertTrue(
            is_raw_or_header_title(
                "令和８年１２月 ３ 日 統合幕僚監部 （お知らせ） 中国軍機の動向について 令和８年１２月３日"
            )
        )
        self.assertFalse(is_raw_or_header_title("統幕：Y-9×2、TB-001×1、空自が緊急発進（12月4日）"))

    def test_short_title_replaces_junk_and_simplified_tags(self):
        table = {
            "id": "t1",
            "source_id": "JP-05",
            "collector": "japan_jcg",
            "occurred_at": "2026-11-30",
            "title": {
                "ja": "( 11/30 現在) （隻） 年 月 日 接続水域入域 領海侵入 1 8 2 4 3 4",
                "en": "( 11/30 現在) （隻） 年 月 日 接続水域入域",
                "zh-Hant": "( 11/30 現在) （隻） 年 月 日 接続水域入域",
            },
        }
        ja = short_title(table, "ja")
        en = short_title(table, "en")
        zh = short_title(table, "zh-Hant")
        self.assertFalse(is_raw_or_header_title(ja))
        self.assertFalse(is_raw_or_header_title(en))
        self.assertFalse(is_raw_or_header_title(zh))
        self.assertIn("2026-11-30", ja)
        self.assertNotIn("表态", ja)
        self.assertNotIn("年 月 日", ja)

        prc = {
            "id": "t2",
            "source_id": "CN-01",
            "collector": "china_mfa",
            "occurred_at": "2026-12-04",
            "prc_statement": True,
            "title": {
                "ja": "中方表态：外交部例行记者会（2026-12-04、台湾）",
                "en": "PRC statement: MFA regular press conference (2026-12-04, 台湾)",
                "zh-Hant": "中方表態：外交部例行記者會（2026-12-04、台湾）",
            },
        }
        polished = polish_titles(prc)
        self.assertIn("中国側の公式立場", polished["title"]["ja"])
        self.assertNotIn("表态", polished["title"]["ja"])
        self.assertIn("臺灣", polished["title"]["zh-Hant"])
        self.assertNotIn("台湾", polished["title"]["zh-Hant"])
        self.assertNotIn("表态", polished["title"]["zh-Hant"])
        self.assertIn("Taiwan", polished["title"]["en"])
        self.assertNotIn("台湾", polished["title"]["en"])

    def test_zh_hant_normalizes_simplified(self):
        self.assertEqual(normalize_title("表态 台湾 记者会", "zh-Hant"), "表態 臺灣 記者會")

    def test_notice_titles_include_scale_and_index(self):
        events = [
            {
                "id": "n1",
                "direction": "china_taiwan",
                "domain": "military",
                "occurred_at": "2026-12-04",
                "published_at": "2026-12-04",
                "grade": "alert",
                "tags": ["territorial_sea"],
                "score_eligible": True,
                "assets": {"ships": 10},
                "sources": [
                    {
                        "country": "japan",
                        "url": "https://www.mod.go.jp/js/x",
                        "role": "primary",
                    }
                ],
            }
        ]
        scores = build_scores(events, date(2026, 12, 5))
        notices = build_notices(events, scores, date(2026, 12, 5))
        obs = [i for i in notices["items"] if i["kind"] == "observation_level"]
        self.assertTrue(obs)
        title = obs[0]["title"]
        self.assertIn("／4", title["ja"])
        self.assertIn("30日指数", title["ja"])
        self.assertIn("/4", title["en"])
        self.assertIn("30-day index", title["en"])
        self.assertIn("／4", title["zh-Hant"])
        self.assertIn("30日指數", title["zh-Hant"])

    def test_weekly_title_uses_dates_not_iso_week(self):
        events = [
            {
                "id": "w1",
                "direction": "china_japan",
                "domain": "military",
                "occurred_at": "2026-12-01",
                "published_at": "2026-12-01",
            }
        ]
        weekly = build_weekly(events, date(2026, 12, 5))
        week = next(w for w in weekly["weeks"] if w["id"] == "2026-W49")
        self.assertNotIn("W49", week["title"]["ja"])
        self.assertNotIn("W49", week["title"]["en"])
        self.assertNotIn("W49", week["title"]["zh-Hant"])
        self.assertIn("2026年11月30日", week["title"]["ja"])
        self.assertIn("12月6日", week["title"]["ja"])
        self.assertIn("30 November", week["title"]["en"])
        self.assertIn("6 December 2026", week["title"]["en"])
        self.assertIn("2026年11月30日", week["title"]["zh-Hant"])


class FeedTests(unittest.TestCase):
    def test_language_specific_feeds_have_short_titles(self):
        from collectors import publish as pub

        events = [
            polish_titles(
                {
                    "id": "feed-1",
                    "direction": "china_japan",
                    "domain": "military",
                    "occurred_at": "2026-11-30",
                    "occurred_at_zone": "JST",
                    "source_id": "JP-05",
                    "collector": "japan_jcg",
                    "title": {
                        "ja": "( 11/30 現在) （隻） 年 月 日 接続水域入域 1 8 2 4 3 4 4 4",
                        "en": "( 11/30 現在) （隻） 年 月 日",
                        "zh-Hant": "( 11/30 現在) （隻） 年 月 日",
                    },
                    "summary": {"ja": "x", "en": "x", "zh-Hant": "x"},
                    "sources": [
                        {
                            "role": "primary",
                            "url": "https://www.kaiho.mlit.go.jp/mission/senkaku/senkaku.html",
                        }
                    ],
                }
            )
        ]
        root = Path(tempfile.mkdtemp())
        old = pub.ROOT
        try:
            pub.ROOT = root
            pub._write_rss(events)
            ja = (root / "feed.xml").read_text(encoding="utf-8")
            en = (root / "feed-en.xml").read_text(encoding="utf-8")
            zh = (root / "feed-zh-Hant.xml").read_text(encoding="utf-8")
        finally:
            pub.ROOT = old
        self.assertIn("<language>ja</language>", ja)
        self.assertIn("<language>en</language>", en)
        self.assertIn("<language>zh-Hant</language>", zh)
        self.assertIn("圧力モニター", ja)
        self.assertIn("Pressure Monitor", en)
        self.assertIn("壓力監測", zh)
        self.assertNotIn("年 月 日", ja)
        self.assertNotIn("年 月 日", en)
        self.assertNotIn("年 月 日", zh)
        self.assertNotIn("表态", ja)
        self.assertNotIn("表态", zh)
        self.assertIn("2026-11-30", ja)


if __name__ == "__main__":
    unittest.main()
