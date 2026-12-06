import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collectors import queue
from collectors.build_seed import build, event
from collectors.import_events import normalize_imported
from collectors.schema import LANGUAGE_METADATA_FIELDS, without_language_metadata
from collectors.shape import shape_event


OLD = {"master_lang": "ja", "title_origin": {"ja": "master"}, "summary_origin": {"en": "translation"}}


class LanguageMetadataTests(unittest.TestCase):
    def test_strip_preserves_every_other_field_and_input(self):
        original = {**OLD, "id": "x", "title": {"ja": "a", "en": "b", "zh-Hant": "c"},
                    "quote_origin": "source", "quote_lang": "source", "needs_review": True,
                    "extra": {"preserved": [1, 2]}}
        snapshot = copy.deepcopy(original)
        self.assertEqual(without_language_metadata(original), {k: v for k, v in original.items() if k not in OLD})
        self.assertEqual(original, snapshot)

    def test_seed_generator_and_helper_do_not_reintroduce_fields(self):
        self.assertTrue(all(LANGUAGE_METADATA_FIELDS.isdisjoint(e) for e in build()))
        item = event(**OLD, id="x", direction="china_taiwan")
        self.assertTrue(LANGUAGE_METADATA_FIELDS.isdisjoint(item))

    def test_import_rejects_old_metadata_but_keeps_localized_content(self):
        title = {"ja": "a", "en": "b", "zh-Hant": "c"}
        item = normalize_imported({**OLD, "id": "x", "direction": "china_taiwan",
                                   "domain": "military", "title": title}, source_name="offline-test")
        self.assertTrue(LANGUAGE_METADATA_FIELDS.isdisjoint(item))
        self.assertEqual(item["title"], title)

    def test_shape_has_no_language_origin_fields(self):
        item = shape_event({**OLD, "id": "x", "url": "https://www.mod.go.jp/js/press/index.html",
                            "direction": "china_japan", "domain": "military", "country": "japan",
                            "occurred_at": "2026-12-01", "published_at": "2026-12-01",
                            "quote": "中国海軍艦艇1隻を確認した。", "title": "ship observation"})
        self.assertIsNotNone(item)
        self.assertTrue(LANGUAGE_METADATA_FIELDS.isdisjoint(item))

    def test_queue_append_dedupe_approve_and_legacy_save(self):
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent)
            (root / "data").mkdir()
            (root / "data/events.json").write_text(json.dumps({"events": [{"id": "published"}]}))
            with patch.multiple(queue, ROOT=root, PENDING=root/"pending.json", APPROVED=root/"approved.json", REJECTED=root/"rejected.json"):
                self.assertEqual(queue.append_candidates([{**OLD, "id": "fresh"}, {"id": "published"}], source_name="offline-test"), 1)
                self.assertEqual(queue.append_candidates([{"id": "fresh"}], source_name="offline-test"), 0)
                stored = queue._load(queue.PENDING)["items"][0]
                self.assertTrue(LANGUAGE_METADATA_FIELDS.isdisjoint(stored))
                self.assertTrue(queue.move("fresh", queue.APPROVED, note="offline-test"))
                approved = queue._load(queue.APPROVED)["items"][0]
                self.assertEqual(approved["status"], "approved")
                self.assertEqual(approved["review_note"], "offline-test")
                self.assertTrue(LANGUAGE_METADATA_FIELDS.isdisjoint(approved))
                self.assertEqual(queue.known_ids(), {"published", "fresh"})
                queue._save(queue.REJECTED, {**OLD, "items": [{**OLD, "id": "legacy", "extra": 7}]})
                rejected = queue._load(queue.REJECTED)
                self.assertEqual(rejected, {"items": [{"id": "legacy", "extra": 7}]})


if __name__ == "__main__":
    unittest.main()
