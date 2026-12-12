import json
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from collectors import publication as p


class EditionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'content').mkdir()
        self.events=[{'id':'event-a','title':'A'}]
        self.notes={'records':[{'id':'note-a','summary':'A'}]}
        self.home={'records':[{'reference':{'kind':'note','id':'note-a'},'title':'A'}]}

    def build(self,day=None):
        return p.build_publication(self.root,self.events,self.notes,self.home,prepare_release=day is not None,
            clock=lambda:datetime.fromisoformat(f'2026-07-{day:02d}T00:00:00+00:00'))

    def test_ordinary_generation_and_duplicate_preparation(self):
        self.assertIsNone(self.build()['publication_at'])
        self.assertFalse((self.root/'content/publication_history.json').exists())
        first=self.build(1);self.assertEqual(first['publication_at'],'2026-07-01T02:00:00+02:00')
        self.assertEqual(first,self.build());self.assertEqual(first,self.build(2))
        self.assertEqual(len(p.history(self.root)['records']),1)

    def test_note_event_home_and_ordinary_preview_do_not_issue(self):
        first=self.build(1)
        self.notes['records'][0]['summary']='Corrected'
        self.assertIsNone(self.build()['publication_at'])
        self.assertEqual(len(p.history(self.root)['records']),1)
        self.notes['records'][0]['summary']='A'
        self.assertEqual(self.build(),first)
        self.events[0]['title']='Corrected'
        self.assertNotEqual(self.build(2)['content_sha256'],first['content_sha256'])
        self.home['records'][0]['title']='Display correction'
        self.assertIsNone(self.build()['publication_at'])
        self.assertEqual(self.build(3)['time_basis'],'edition_issue')

    def test_withdrawal_and_restoration_are_consecutive_editions(self):
        first=self.build(1);note=self.notes['records'].pop();ref=self.home['records'].pop()
        withdrawn=self.build(2);self.notes['records'].append(note);self.home['records'].append(ref)
        restored=self.build(3)
        self.assertEqual(restored['content_sha256'],first['content_sha256'])
        self.assertNotEqual(restored['publication_at'],first['publication_at'])
        self.assertNotEqual(withdrawn['content_sha256'],first['content_sha256'])
        self.assertEqual(restored,self.build(4));self.assertEqual(len(p.history(self.root)['records']),3)

    def test_bad_clock_cannot_change_ledger(self):
        self.build(2);self.events[0]['title']='B'
        before=(self.root/'content/publication_history.json').read_bytes()
        with self.assertRaises(ValueError):self.build(1)
        self.assertEqual(before,(self.root/'content/publication_history.json').read_bytes())

    def test_known_receipt_retained_and_missing_fields_rejected(self):
        value=self.build(1);ledger=p.history(self.root);row=ledger['records'][0]
        row.update(time_basis='known_publication',commit='a'*40,deployment_id='b2ab8c0b-8a05-45f8-a1a1-8fbe93c173d0')
        path=self.root/'content/publication_history.json';path.write_text(json.dumps(ledger))
        self.assertEqual(self.build(2)['publication_at'],value['publication_at'])
        del row['commit'];path.write_text(json.dumps(ledger))
        with self.assertRaises(ValueError):self.build()

    def test_three_way_binding_rejects_content_metadata_or_ledger_mismatch(self):
        data=self.root/'data';data.mkdir()
        record=self.build(1)
        inputs={'events.json':{'events':self.events},'economic_updates.json':self.notes,'home_updates.json':self.home,'publication.json':record}
        for name,value in inputs.items():(data/name).write_text(json.dumps(value))
        self.assertTrue(p.check_binding(self.root))
        for name in ['events.json','publication.json']:
            path=data/name;original=path.read_bytes();value=json.loads(original)
            if name=='events.json':value['events'][0]['title']='Mismatch'
            else:value['content_sha256']='0'*64
            path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):p.check_binding(self.root)
            path.write_bytes(original)
        ledger=self.root/'content/publication_history.json';value=json.loads(ledger.read_text());value['records'][-1]['content_sha256']='0'*64;ledger.write_text(json.dumps(value))
        with self.assertRaises(ValueError):p.check_binding(self.root)

    def test_current_unrecorded_edition_is_valid_but_false_claim_is_not(self):
        self.build(1);self.events[0]['title']='New content'
        unrecorded=self.build();self.assertIsNone(unrecorded['publication_at'])
        data=self.root/'data';data.mkdir()
        for name,value in {'events.json':{'events':self.events},'economic_updates.json':self.notes,'home_updates.json':self.home,'publication.json':unrecorded}.items():
            (data/name).write_text(json.dumps(value))
        self.assertTrue(p.check_binding(self.root))
        false=dict(unrecorded,publication_at='2026-07-02T02:00:00+02:00',time_basis='edition_issue')
        (data/'publication.json').write_text(json.dumps(false))
        with self.assertRaises(ValueError):p.check_binding(self.root)


if __name__=='__main__':unittest.main()
