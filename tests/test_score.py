import unittest
from datetime import date

from collectors.schema import RECORD_DIRECTIONS, V1_DIRECTIONS
from collectors.score import build_scores, index_on, observation_level, recency
from collectors.validate import Reject, validate_event


def _event(**kwargs):
    base = {
        "id": "abc123abc123abcd",
        "occurred_at": "2026-12-01",
        "published_at": "2026-12-02",
        "direction": "china_taiwan",
        "domain": "military",
        "title": {"en": "t", "ja": "t", "zh-Hant": "t"},
        "title_origin": {"ja": "master", "en": "translation", "zh-Hant": "translation"},
        "master_lang": "ja",
        "assets": {"aircraft": 7, "ships": 8},
        "sources": [
            {
                "country": "taiwan",
                "publisher": "MND",
                "url": "https://www.mnd.gov.tw/news/plaact/1",
                "published_at": "2026-12-02",
                "quote": "偵獲共機7架次、共艦8艘",
                "role": "primary",
            }
        ],
        "perspectives": {},
    }
    base.update(kwargs)
    return base


class ScoreTests(unittest.TestCase):
    def test_recency_bands(self):
        self.assertEqual(recency(0), 1.0)
        self.assertEqual(recency(7), 1.0)
        self.assertEqual(recency(8), 0.70)
        self.assertEqual(recency(15), 0.40)
        self.assertEqual(recency(30), 0.0)

    def test_index_caps_and_window(self):
        events = [_event(grade="alert", assets={"aircraft": 33, "ships": 8}, occurred_at="2026-11-27")]
        idx = index_on(events, "china_taiwan", "military", date(2026, 12, 5))
        self.assertGreater(idx, 0)
        self.assertLessEqual(idx, 100)
        old = index_on(events, "china_taiwan", "military", date(2026, 10, 1))
        self.assertEqual(old, 0)

    def test_reject_unquoted_number(self):
        with self.assertRaises(Reject):
            validate_event(_event(assets={"aircraft": 99, "ships": 8}))

    def test_observation_bands(self):
        self.assertEqual(observation_level(0), 1)
        self.assertEqual(observation_level(1), 2)
        self.assertEqual(observation_level(14.9), 2)
        self.assertEqual(observation_level(15), 3)
        self.assertEqual(observation_level(40), 4)
        self.assertIsNone(observation_level(None))

    def test_v1_excludes_japan_and_taiwan_to_china(self):
        self.assertEqual(V1_DIRECTIONS, ("china_taiwan", "china_japan"))
        self.assertTrue(set(RECORD_DIRECTIONS).isdisjoint(V1_DIRECTIONS))

    def test_record_cells_unscored(self):
        events = [_event(direction="japan_china", domain="opinion", action_kind="protest_demarche")]
        self.assertIsNone(index_on(events, "japan_china", "opinion", date(2026, 12, 5)))
        cell = next(
            c
            for c in build_scores(events, date(2026, 12, 5))["cells"]
            if c["direction"] == "japan_china" and c["domain"] == "opinion"
        )
        self.assertEqual(cell["view"], "record")
        self.assertFalse(cell["scored"])
        self.assertIsNone(cell["index"])
        self.assertIsNone(cell["observation_level"])

    def test_g7_not_japan_china_opinion_pressure(self):
        g7 = _event(
            direction="japan_china",
            domain="opinion",
            action_kind="official_statement",
            score_eligible=False,
            tags=["g7", "us_g7_perspective"],
        )
        self.assertIsNone(index_on([g7], "japan_china", "opinion", date(2026, 12, 5)))
        self.assertEqual(index_on([g7], "china_japan", "opinion", date(2026, 12, 5)), 0)

    def test_reject_china_only(self):
        with self.assertRaises(Reject):
            validate_event(
                _event(
                    sources=[
                        {
                            "country": "china",
                            "publisher": "MFA",
                            "url": "https://www.mfa.gov.cn/x",
                            "published_at": "2026-12-01",
                            "quote": "共機7架次",
                            "role": "china_stated_position",
                        }
                    ]
                )
            )


class CnJpMapTests(unittest.TestCase):
    def test_maps_china_statement_to_counterpart(self):
        from collectors.map_cn_jp import map_event

        ev = map_event(
            {
                "id": "cnjp-test-1",
                "date": "2026-11-06",
                "direction": "CN→JP",
                "domain": "economic",
                "summary_ja": "中国商務部は日本原産の輸入に対する反ダンピング調査を開始した。",
                "summary_en": "MOFCOM opened an anti-dumping investigation on Japanese imports.",
                "summary_zh_hant": "中國商務部對日本原產進口展開反傾銷調查。",
                "source_url": "https://www.mofcom.gov.cn/x",
                "source_org": "MOFCOM",
                "source_type": "中方自述",
                "dimension": "D3",
                "verified": True,
                "additional_source_urls": ["https://www.mofcom.gov.cn/y"],
                "report_dates": ["2026-11-07"],
            }
        )
        self.assertEqual(ev["direction"], "china_japan")
        self.assertEqual(ev["sources"][0]["role"], "china_stated_position")
        self.assertEqual(ev["perspectives"]["japan"]["status"], "none")
        self.assertEqual(ev["perspectives"]["china_stated_position"]["status"], "found")
        self.assertTrue({"master_lang", "title_origin", "summary_origin"}.isdisjoint(ev))
        self.assertTrue(ev["needs_human_review"])
        self.assertEqual(ev["additional_source_urls"], ["https://www.mofcom.gov.cn/y"])
        self.assertEqual(ev["dimension"], "D3")
        validate_event(ev)

    def test_jcg_daily_raises_military_index(self):
        from collectors.score import index_on

        empty = index_on([], "china_japan", "military", date(2026, 12, 5), jcg_daily=None)
        rows = [{"date": "2026-12-01", "contiguous_zone_ships": 4, "territorial_sea_ships": 2, "verified": True}]
        with_daily = index_on([], "china_japan", "military", date(2026, 12, 5), jcg_daily=rows)
        self.assertEqual(empty, 0)
        self.assertGreater(with_daily, empty)


class ImportTests(unittest.TestCase):
    def test_empty_example_file(self):
        from pathlib import Path

        from collectors.import_events import import_file

        result = import_file(Path(__file__).resolve().parent.parent / "data" / "import" / "extra.example.json")
        self.assertEqual(result["read"], 0)
        self.assertEqual(result["queued"], 0)

    def test_import_queues_then_cleanup(self):
        import json
        import tempfile
        from pathlib import Path

        from collectors.import_events import import_file
        from collectors.queue import PENDING, _load, _save

        before = _load(PENDING)
        payload = {
            "events": [
                {
                    "id": "importtest00000001",
                    "direction": "china_japan",
                    "domain": "economic",
                    "occurred_at": "2026-12-01",
                    "published_at": "2026-12-01",
                    "title": {"ja": "試験", "en": "test", "zh-Hant": "試驗"},
                    "sources": [
                        {
                            "url": "https://www.meti.go.jp/x",
                            "role": "primary",
                            "country": "japan",
                            "published_at": "2026-12-01",
                            "quote": "x",
                        }
                    ],
                }
            ]
        }
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump(payload, handle, ensure_ascii=False)
        handle.close()
        path = Path(handle.name)
        try:
            result = import_file(path, source_name="test_import")
            self.assertEqual(result["shaped"], 1)
            self.assertIn(result["queued"], (0, 1))
        finally:
            _save(PENDING, before)
            path.unlink(missing_ok=True)


class TimezoneTests(unittest.TestCase):
    def test_zulu_and_jst_become_zurich_offset(self):
        from collectors.timeutil import rewrite_timestamp

        self.assertEqual(rewrite_timestamp("2026-12-05T12:53:31Z"), "2026-12-05T13:53:31+01:00")
        self.assertEqual(rewrite_timestamp("2026-12-05 20:57 JST"), "2026-12-05T12:57:00+01:00")
        self.assertEqual(rewrite_timestamp("2026-07-01T12:00:00Z"), "2026-07-01T14:00:00+02:00")
        self.assertEqual(rewrite_timestamp("2026-12-05T18:00:00+05:30"), "2026-12-05T13:30:00+01:00")

    def test_now_iso_uses_zurich_offset(self):
        from collectors.timeutil import now_iso

        stamp = now_iso()
        self.assertTrue(stamp.endswith("+01:00") or stamp.endswith("+02:00"), stamp)
        self.assertNotIn("Z", stamp)

    def test_source_dates_keep_calendar_and_label(self):
        from collectors.timeutil import attach_source_zones, source_date_label

        ev = attach_source_zones(
            {
                "occurred_at": "2026-12-04",
                "sources": [{"country": "japan", "role": "primary", "published_at": "2026-12-04"}],
            }
        )
        self.assertEqual(ev["occurred_at"], "2026-12-04")
        self.assertEqual(ev["occurred_at_zone"], "JST")
        self.assertEqual(source_date_label(ev["occurred_at"], ev["occurred_at_zone"]), "2026-12-04 (JST)")

    def test_build_check_rejects_non_zurich_offset(self):
        import tempfile
        from pathlib import Path

        from collectors.timeutil import assert_build_clocks

        tmp = Path(tempfile.mkdtemp())
        (tmp / "data").mkdir()
        (tmp / "data" / "events.json").write_text(
            '{"timezone": "Europe/Zurich", "updated_at": "2026-12-05T21:00:00+05:30"}\n',
            encoding="utf-8",
        )
        with self.assertRaises(SystemExit) as ctx:
            assert_build_clocks(tmp)
        self.assertIn("Europe/Zurich", str(ctx.exception))
        (tmp / "data" / "events.json").write_text(
            '{"timezone": "Europe/Zurich", "updated_at": "2026-12-05T10:00:00-05:00"}\n',
            encoding="utf-8",
        )
        with self.assertRaises(SystemExit):
            assert_build_clocks(tmp)
        (tmp / "data" / "events.json").write_text(
            '{"timezone": "Europe/Paris", "updated_at": "2026-12-05T12:00:00+01:00"}\n',
            encoding="utf-8",
        )
        with self.assertRaises(SystemExit):
            assert_build_clocks(tmp)
        (tmp / "data" / "events.json").write_text(
            '{"timezone": "Europe/Zurich", "updated_at": "2026-12-05T12:00:00+01:00"}\n',
            encoding="utf-8",
        )
        payload = '{"timezone": "Europe/Zurich", "as_of_timezone": "Europe/Zurich", "updated_at": "2026-12-05T12:00:00+01:00"}\n'
        (tmp / "data/events.json").write_text(payload, encoding="utf-8")
        (tmp / "data/daily_checks.json").write_text('{"timezone":"Europe/Zurich","records":[]}', encoding="utf-8")
        (tmp / "data/economic_updates.json").write_text('{"timezone":"Europe/Zurich","records":[]}', encoding="utf-8")
        (tmp / "data/latest_retrievals.json").write_text('{"timezone":"Europe/Zurich","originals":[]}', encoding="utf-8")
        (tmp / "data/home_updates.json").write_text('{"timezone":"Europe/Zurich","records":[]}', encoding="utf-8")
        for name in ("scores.json", "health.json", "sources.json", "alerts.json", "weekly.json"):
            (tmp / "data" / name).write_text(payload, encoding="utf-8")
        feed = (
            '<?xml version="1.0"?><rss version="2.0"><channel>'
            "<lastBuildDate>Sat, 05 Dec 2026 12:00:00 +0100</lastBuildDate>"
            "</channel></rss>\n"
        )
        (tmp / "feed.xml").write_text(feed, encoding="utf-8")
        (tmp / "weekly.xml").write_text(feed, encoding="utf-8")
        (tmp / "feed-en.xml").write_text(feed, encoding="utf-8")
        (tmp / "feed-zh-Hant.xml").write_text(feed, encoding="utf-8")
        (tmp / "weekly-en.xml").write_text(feed, encoding="utf-8")
        (tmp / "weekly-zh-Hant.xml").write_text(feed, encoding="utf-8")
        assert_build_clocks(tmp)
        (tmp / "data/economic_updates.json").write_text('{"timezone":"Europe/Zurich","records":[{"observed_at":"2026-12-08T01:07:10Z"}]}', encoding="utf-8")
        with self.assertRaises(SystemExit):
            assert_build_clocks(tmp)
        (tmp / "data/economic_updates.json").write_text('{"timezone":"Europe/Zurich","records":[]}', encoding="utf-8")
        (tmp / "data/latest_retrievals.json").write_text('{"timezone":"Europe/Zurich","originals":[{"first_retrieved_at":"2026-12-08T01:07:10Z"}]}', encoding="utf-8")
        with self.assertRaises(SystemExit):
            assert_build_clocks(tmp)


class DigestTests(unittest.TestCase):
    def test_freight_and_semiconductors_not_in_v1_indicators(self):
        from collectors.schema import CT_MILITARY_INDICATORS, V1_NOT_YET_CALCULATED

        self.assertEqual(V1_NOT_YET_CALCULATED, ("freight", "semiconductors"))
        self.assertTrue(set(V1_NOT_YET_CALCULATED).isdisjoint(CT_MILITARY_INDICATORS))

    def test_weekly_groups_iso_week(self):
        from collectors.digest import build_weekly, iso_week_id

        events = [
            _event(id="aaaaaaaaaaaaaaaa", occurred_at="2026-12-01", published_at="2026-12-01"),
            _event(id="bbbbbbbbbbbbbbbb", occurred_at="2026-11-25", published_at="2026-11-25"),
        ]
        weekly = build_weekly(events, date(2026, 12, 5))
        self.assertFalse(weekly["channels"]["social_posting"])
        self.assertFalse(weekly["channels"]["email"])
        by_id = {w["id"]: w for w in weekly["weeks"]}
        self.assertEqual(iso_week_id(date(2026, 12, 1)), "2026-W49")
        self.assertEqual(by_id["2026-W49"]["event_count"], 1)
        self.assertEqual(by_id["2026-W48"]["event_count"], 1)

    def test_notices_include_observation_level_and_no_social(self):
        from collectors.digest import build_notices
        from collectors.score import build_scores

        events = [_event(grade="alert", tags=["territorial_sea"], occurred_at="2026-12-04")]
        events[0]["observation_level"] = 4
        scores = build_scores(events, date(2026, 12, 5))
        notices = build_notices(events, scores, date(2026, 12, 5))
        self.assertTrue(notices["channels"]["on_site"])
        self.assertTrue(notices["channels"]["rss"])
        self.assertFalse(notices["channels"]["social_posting"])
        kinds = {item["kind"] for item in notices["items"]}
        self.assertIn("observation_level", kinds)
        self.assertNotIn("event", kinds)

    def test_map_event_uses_language_names(self):
        from collectors.map_cn_jp import map_event
        from collectors.schema import ISLANDS_EN, ISLANDS_JA, ISLANDS_ZH

        old_cjk = "尖閣諸島／x／釣魚臺列嶼"
        old_en = "the Senkaku Islands / Diaoyudao Islands / Diaoyutai Isl" + "ets"
        ev = map_event(
            {
                "id": "cnjp-name-1",
                "date": "2026-11-26",
                "direction": "CN→JP",
                "domain": "opinion",
                "summary_ja": f"日本船舶が{old_cjk}の領海に侵入した。",
                "summary_en": f"A Japanese vessel entered the territorial sea of {old_en}.",
                "summary_zh_hant": f"日本船舶侵入{old_cjk}領海。",
                "source_url": "https://www.mfa.gov.cn/x",
                "source_org": "MFA",
                "source_type": "中方自述",
                "verified": True,
            }
        )
        self.assertEqual(ev["title"]["ja"], f"日本船舶が{ISLANDS_JA}の領海に侵入した。")
        self.assertEqual(ev["title"]["zh-Hant"], f"日本船舶侵入{ISLANDS_ZH}領海。")
        self.assertIn(ISLANDS_EN, ev["title"]["en"])
        self.assertNotIn("Isl" + "ets", ev["title"]["en"])
        self.assertIn("当該諸島", ev["summary"]["ja"])
        self.assertIn("the islands", ev["summary"]["en"])
        self.assertIn("該島群", ev["summary"]["zh-Hant"])


if __name__ == "__main__":
    unittest.main()
