import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from collectors import economic_updates as notes
from collectors import publish as publisher


class EconomicUpdateTests(unittest.TestCase):
    repo = Path(__file__).resolve().parents[1]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'site'
        shutil.copytree(self.repo, self.root, ignore=shutil.ignore_patterns('.git', '__pycache__'))

    def edit(self, callback):
        path = self.root / 'content/economic_updates.json'
        value = json.loads(path.read_text())
        callback(value['records'][0])
        path.write_text(json.dumps(value, ensure_ascii=False))

    def test_actual_original_quote_observation_and_determinism(self):
        first = notes.build_updates(self.root)
        self.assertEqual(first, notes.build_updates(self.root))
        record = first['records'][0]
        self.assertEqual(record['observed_at'], '2026-12-08T02:07:10+01:00')
        self.assertEqual(record['original_quote'], '12月08日 令和8年11月上中旬分速報発表')
        self.assertIsNone(record['publication_date'])
        self.assertFalse(record['score_eligible'])

    def test_mismatched_quote_or_period_rejected(self):
        self.edit(lambda r: r.update(statistical_period_text='令和8年6月分'))
        with self.assertRaisesRegex(ValueError, 'quotation or period mismatch'):
            notes.build_updates(self.root)

    def test_source_change_rejected(self):
        self.edit(lambda r: r.update(source_url='https://example.com/'))
        with self.assertRaisesRegex(ValueError, 'source invalid'):
            notes.build_updates(self.root)

    def test_original_mutation_rejected(self):
        data = notes.build_updates(self.root)['records'][0]
        path = self.root / data['original_path']
        path.write_bytes(path.read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'integrity mismatch'):
            notes.build_updates(self.root)

    def test_observation_cannot_be_advanced_or_used_as_publication(self):
        self.edit(lambda r: r.update(publication_date='2026-12-09'))
        with self.assertRaisesRegex(ValueError, 'publication date'):
            notes.build_updates(self.root)

    def test_saved_request_and_manifest_both_required(self):
        path = self.root / 'data/raw/manifest.jsonl'
        rows = [json.loads(s) for s in path.read_text().splitlines()]
        for row in rows:
            if row.get('sha256') == '93ef831a6db8021d58c4ada68a91e9ab13e4b57dd444cf7781ecf4969e064720':
                row['fetched_at_utc'] = '2026-12-09T01:07:10Z'
        path.write_text('\n'.join(json.dumps(r) for r in rows))
        with self.assertRaisesRegex(ValueError, 'manifest binding mismatch'):
            notes.build_updates(self.root)

    def test_later_source_status_does_not_redate_historical_note(self):
        expected = notes.build_updates(self.root)
        (self.root / 'data/sources_status.json').write_text('{"updated_at":"2026-12-09T02:07:10+01:00","sources":[]}')
        self.assertEqual(notes.build_updates(self.root), expected)

    def test_invalid_note_stops_before_publisher_writes(self):
        self.edit(lambda r: r.update(source_date_text='12月09日'))
        before = {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob('*') if p.is_file()}
        with patch.object(publisher, 'ROOT', self.root), patch.object(publisher, 'DATA', self.root / 'data'):
            with self.assertRaisesRegex(ValueError, 'quotation or period mismatch'):
                publisher.publish()
        after = {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
