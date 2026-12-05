import unittest

from collectors.shape import shape_event
from collectors.textutil import in_window, parse_minguo, parse_reiwa
from collectors.validate import validate_event


class ShapeTests(unittest.TestCase):
    def test_mnd_candidate_validates(self):
        event = shape_event(
            {
                "id": "test-mnd-1",
                "url": "https://www.mnd.gov.tw/news/plaact/88400",
                "direction": "china_taiwan",
                "domain": "military",
                "occurred_at": "2026-12-05",
                "published_at": "2026-12-05",
                "quote": "偵獲共機23架次、共艦9艘及公務船1艘",
                "assets": {"aircraft": 23, "ships": 9, "official_ships": 1},
                "publisher": "Taiwan Ministry of National Defense",
                "country": "taiwan",
                "title": "Taiwan MND daily report",
                "collector": "taiwan_mnd",
                "source_id": "TW-01",
            }
        )
        self.assertIsNotNone(event)
        validate_event(event)

    def test_prc_statement_validates(self):
        event = shape_event(
            {
                "id": "test-cn-1",
                "url": "https://www.mfa.gov.cn/web/fyrbt_673021/jzhsl_673025/202612/t20261204.html",
                "direction": "china_japan",
                "domain": "opinion",
                "occurred_at": "2026-12-04",
                "published_at": "2026-12-04",
                "quote": "发言人就日本有关动向回答了提问。",
                "publisher": "Ministry of Foreign Affairs of the PRC",
                "country": "china",
                "title": "regular press conference",
                "prc_statement": True,
            }
        )
        self.assertTrue(event["allow_china_position_record"])
        self.assertIn("中国側の公式立場", event["title"]["ja"])
        validate_event(event)

    def test_dimension_copies_through(self):
        event = shape_event(
            {
                "id": "test-dim-1",
                "url": "https://www.mod.go.jp/js/press/index.html",
                "direction": "china_japan",
                "domain": "military",
                "occurred_at": "2026-12-01",
                "published_at": "2026-12-01",
                "quote": "中国海軍艦艇1隻を確認した。",
                "publisher": "Japan Joint Staff",
                "country": "japan",
                "title": "ship observation",
                "dimension": "D1",
            }
        )
        self.assertEqual(event["dimension"], "D1")
        validate_event(event)

    def test_rejects_non_government_url(self):
        self.assertIsNone(
            shape_event(
                {
                    "url": "https://example.com/story",
                    "direction": "china_japan",
                    "domain": "opinion",
                    "occurred_at": "2026-12-01",
                    "published_at": "2026-12-01",
                    "quote": "hello",
                    "country": "japan",
                }
            )
        )


class DateTests(unittest.TestCase):
    def test_minguo_and_reiwa(self):
        self.assertEqual(parse_minguo("115.12.05 即時軍事動態"), "2026-12-05")
        self.assertEqual(parse_reiwa("令和８年１２月４日"), "2026-12-04")
        self.assertTrue(in_window("2026-11-01"))
        self.assertFalse(in_window("2026-09-01"))


if __name__ == "__main__":
    unittest.main()
