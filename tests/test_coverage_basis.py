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
            before = self.snapshot(root)
            # The real entry reads seed + approved queue, not its own generated
            # events as a second-round source for title normalization.
            records = publisher.load_approved()
            with patch.object(publisher, 'ROOT', root), patch.object(publisher, 'DATA', root / 'data'), patch.object(publisher, 'load_approved', return_value=copy.deepcopy(records)):
                self.assertEqual(publisher.publish(), {'published': 147, 'rejected': []})
            after = self.snapshot(root)
            changed = {p for p in before if before[p] != after.get(p)}
            self.assertLessEqual(changed, {'data/health.json'})
            self.assertLessEqual(set(after) - set(before), {'data/daily_checks.json'})
            self.assertEqual(json.loads((root / 'data/events.json').read_text())['updated_at'], '2026-12-08T02:08:34+01:00')
            self.assertEqual(json.loads((root / 'data/scores.json').read_text())['as_of'], '2026-12-05')


if __name__ == '__main__':
    unittest.main()
