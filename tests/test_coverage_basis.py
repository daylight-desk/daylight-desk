"""A daily metadata refresh cannot authorize new coverage or effective content."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from collectors import coverage_anchor as anchor
from collectors import publish as publisher


class CoverageBasisTests(unittest.TestCase):
    repo = Path(__file__).resolve().parents[1]

    def clone(self, root):
        shutil.copytree(self.repo, root, ignore=shutil.ignore_patterns('.git', '__pycache__'))

    def snapshot(self, root):
        return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}

    def test_recorded_daily_transition_preserves_effective_basis(self):
        self.assertEqual(anchor.supported_day(self.repo).isoformat(), '2026-12-05')
        profile = json.loads((self.repo / 'collectors/coverage_basis.json').read_text())
        self.assertEqual(profile['source_commit'], 'a1632c8f2d0456ee81434de7c56000a0c145795d')
        for path, row in profile['files'].items():
            body = (self.repo / path).read_bytes()
            self.assertEqual(hashlib.sha256(body).hexdigest(), row['sha256'])
            value = json.loads(body)
            value.pop('updated_at', None)
            semantic = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
            self.assertEqual(hashlib.sha256(semantic).hexdigest(), row['effective_content_sha256'])

    def test_free_profile_rewrite_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'site'
            self.clone(root)
            profile = root / 'collectors/coverage_basis.json'
            profile.write_text(profile.read_text() + ' ')
            before = self.snapshot(root)
            with patch.object(publisher, 'ROOT', root), patch.object(publisher, 'DATA', root / 'data'):
                with self.assertRaisesRegex(ValueError, 'provenance changed'):
                    publisher.publish()
            self.assertEqual(before, self.snapshot(root))

    def test_unrecorded_metadata_change_stops_without_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'site'
            self.clone(root)
            target = root / 'data/alerts.json'
            value = json.loads(target.read_text())
            value['updated_at'] = '2026-12-09T02:08:34+01:00'
            target.write_text(json.dumps(value))
            before = self.snapshot(root)
            with patch.object(publisher, 'ROOT', root), patch.object(publisher, 'DATA', root / 'data'):
                with self.assertRaisesRegex(ValueError, 'supported coverage changed'):
                    publisher.publish()
            self.assertEqual(before, self.snapshot(root))

    def test_replacing_full_hash_alone_cannot_adopt_changed_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'site'
            self.clone(root)
            target = root / 'data/weekly.json'
            value = json.loads(target.read_text())
            value['unauthorized_effective_field'] = 'new content'
            body = json.dumps(value).encode()
            target.write_bytes(body)
            path = root / 'collectors/coverage_basis.json'
            profile = json.loads(path.read_text())
            profile['files']['data/weekly.json']['sha256'] = hashlib.sha256(body).hexdigest()
            body = json.dumps(profile).encode()
            path.write_bytes(body)
            # Even deliberately changing the envelope and exact hash in trusted
            # code does not remove the independent effective-content check.
            before = self.snapshot(root)
            with patch.object(anchor, 'PROFILE_SHA256', hashlib.sha256(body).hexdigest()), patch.object(publisher, 'ROOT', root), patch.object(publisher, 'DATA', root / 'data'):
                with self.assertRaisesRegex(ValueError, 'effective content changed'):
                    publisher.publish()
            self.assertEqual(before, self.snapshot(root))

    def test_normal_export_retains_new_daily_data_and_old_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'site'
            self.clone(root)
            initial_content = json.loads((root / 'data/events.json').read_text())
            initial_content_stamp = initial_content['updated_at']
            before = self.snapshot(root)
            # The real entry reads seed + approved queue, not its own generated
            # events as a second-round source for title normalization.
            records = publisher.load_approved()
            initial_ids = {row['id'] for row in records}
            self.assertEqual(len(records), len(initial_ids))
            self.assertEqual({row['id'] for row in initial_content['events']}, initial_ids)
            with patch.object(publisher, 'ROOT', root), patch.object(publisher, 'DATA', root / 'data'), patch.object(publisher, 'load_approved', return_value=copy.deepcopy(records)):
                self.assertEqual(publisher.publish(), {'published': len(initial_ids), 'rejected': []})
            after = self.snapshot(root)
            changed = {p for p in before if before[p] != after.get(p)}
            self.assertLessEqual(changed, {'data/health.json'})
            self.assertLessEqual(set(after) - set(before), {'data/daily_checks.json'})
            self.assertEqual(json.loads((root / 'data/events.json').read_text())['updated_at'], initial_content_stamp)
            self.assertEqual(json.loads((root / 'data/scores.json').read_text())['as_of'], '2026-12-05')

    def test_content_change_advances_content_clock_without_changing_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'site'
            self.clone(root)
            path = root / 'data/events.json'
            prior = json.loads(path.read_text())
            # An explicit fixture clock does not depend on the current site's
            # generated timestamp. Production clocks remain untouched.
            prior['updated_at'] = '2026-12-08T02:08:34+01:00'
            path.write_text(json.dumps(prior))
            coverage = {name: (root / 'data' / name).read_bytes()
                        for name in ('scores.json', 'alerts.json', 'weekly.json')}
            collector_time = json.loads((root / 'data/health.json').read_text())['collector_success_at']
            records = copy.deepcopy(publisher.load_approved())
            records[0]['summary']['en'] += ' Additional source detail.'
            expected_summary = records[0]['summary']['en']
            expected_id = records[0]['id']
            new_stamp = '2026-12-10T12:00:00+01:00'
            with patch.object(publisher, 'ROOT', root), patch.object(publisher, 'DATA', root / 'data'), patch.object(publisher, 'load_approved', return_value=records), patch.object(publisher, 'now_iso', return_value=new_stamp):
                result = publisher.publish()
            self.assertEqual(result, {'published': len(prior['events']), 'rejected': []})
            output = json.loads(path.read_text())
            self.assertEqual(output['updated_at'], new_stamp)
            self.assertNotEqual(output['updated_at'], prior['updated_at'])
            self.assertEqual(next(e for e in output['events'] if e['id'] == expected_id)['summary']['en'], expected_summary)
            health = json.loads((root / 'data/health.json').read_text())
            self.assertEqual(health['content_updated_at'], new_stamp)
            self.assertEqual(health['collector_success_at'], collector_time)
            self.assertTrue(health['coverage_held'])
            for name, body in coverage.items():
                self.assertEqual((root / 'data' / name).read_bytes(), body)


if __name__ == '__main__':
    unittest.main()
