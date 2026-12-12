import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from collectors import publication as p


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'content').mkdir()
        self.events = [{'id': 'event-a', 'title': {'en': 'A'}}]
        self.notes = {'records': [{'id': 'note-a', 'summary': {'en': 'A'}}]}

    def response(self, status='success', at='2026-12-12T00:02:53.758376Z', identity='b2ab8c0b-8a05-45f8-a1a1-8fbe93c173d0'):
        return {'id': identity, 'environment': 'production',
                'url': 'https://' + identity[:8] + '.daylight-desk.pages.dev',
                'latest_stage': {'name': 'deploy', 'status': status, 'ended_on': at},
                'deployment_trigger': {'metadata': {'branch': 'main', 'commit_hash': 'a' * 40}}}

    def record(self, **kwargs):
        def read(root, commit, path):
            return {'events': self.events} if path == 'data/events.json' else self.notes
        with patch.object(p, 'git_json', side_effect=read):
            return p.record_deployment(self.root, self.response(**kwargs))

    def test_note_only_event_only_and_empty_run(self):
        self.record()
        first = p.build_publication(self.root, self.events, self.notes)
        self.assertEqual(first['published_at'], '2026-12-12T01:02:53.758376+01:00')
        self.assertEqual(first, p.build_publication(self.root, self.events, self.notes))
        self.assertFalse(self.record(at='2026-12-13T00:00:00Z'))
        self.assertEqual(first, p.build_publication(self.root, self.events, self.notes))
        self.notes['records'].append({'id': 'note-b', 'summary': {'en': 'B'}})
        self.assertIsNone(p.build_publication(self.root, self.events, self.notes)['published_at'])
        self.record(at='2026-12-13T00:00:00Z', identity='c2ab8c0b-8a05-45f8-a1a1-8fbe93c173d0')
        self.assertEqual(p.build_publication(self.root, self.events, self.notes)['published_at'], '2026-12-13T01:00:00+01:00')
        self.events[0]['title']['en'] = 'Corrected'
        self.assertIsNone(p.build_publication(self.root, self.events, self.notes)['published_at'])
        self.record(at='2026-12-14T00:00:00Z', identity='d2ab8c0b-8a05-45f8-a1a1-8fbe93c173d0')
        self.assertEqual(len(p.history(self.root)['records']), 3)

    def test_correction_withdrawal_failure_and_rerun(self):
        self.record()
        for change in ['correct', 'withdraw']:
            if change == 'correct':
                self.notes['records'][0]['summary']['en'] = 'Corrected'
            else:
                self.notes['records'].clear()
            before = (self.root / 'content/publication_history.json').read_bytes()
            with self.assertRaises(ValueError):
                self.record(status='failure')
            self.assertEqual(before, (self.root / 'content/publication_history.json').read_bytes())
            self.assertIsNone(p.build_publication(self.root, self.events, self.notes)['published_at'])
        self.record(at='2026-12-13T00:00:00Z', identity='c2ab8c0b-8a05-45f8-a1a1-8fbe93c173d0')
        before = (self.root / 'content/publication_history.json').read_bytes()
        self.assertFalse(self.record(at='2026-12-14T00:00:00Z'))
        self.assertEqual(before, (self.root / 'content/publication_history.json').read_bytes())

    def test_missing_legacy_and_bad_or_wrong_receipts(self):
        self.assertIsNone(p.build_publication(self.root, self.events, self.notes)['published_at'])
        for key, value in [('environment', 'preview'), ('url', 'https://example.com')]:
            response = self.response()
            response[key] = value
            with self.assertRaises(ValueError):
                p.record_deployment(self.root, response)
        with self.assertRaises(ValueError):
            self.record(at='2026-12-12T00:00:00')
        self.assertFalse((self.root / 'content/publication_history.json').exists())

    def test_order_determinism_and_dst(self):
        self.events.append({'id': 'b'})
        self.assertEqual(p.content_digest(self.events, self.notes), p.content_digest(list(reversed(self.events)), self.notes))
        self.record(at='2026-07-01T00:00:00Z')
        self.assertEqual(p.build_publication(self.root, self.events, self.notes)['published_at'], '2026-07-01T02:00:00+02:00')


if __name__ == '__main__':
    unittest.main()
