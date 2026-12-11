from pathlib import Path
import hashlib
import json
import tempfile
import unittest
from collectors.latest_information import build_retrieval_index


class LatestRetrievalTests(unittest.TestCase):
    def setup_case(self, root):
        body=b'<html>official public economic original</html>';digest=hashlib.sha256(body).hexdigest()
        raw=root/'data/raw'/digest[:2]/digest;raw.parent.mkdir(parents=True);raw.write_bytes(body)
        row={'url':'https://www.customs.go.jp/toukei/info/index.htm','sha256':digest,'bytes':len(body),'status':200,
             'path':'data/raw/'+digest[:2]+'/'+digest,'fetched_at_utc':'2026-12-08T01:07:10Z'}
        notice={'source_url':row['url'],'original_sha256':digest,'observed_at':'2026-12-08T02:07:10+01:00'}
        return row,notice

    def test_refetch_same_content_keeps_first_new_original_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);row,notice=self.setup_case(root)
            later={**row,'fetched_at_utc':'2026-12-10T12:00:00Z'}
            failed={**row,'status':503,'fetched_at_utc':'2026-12-11T12:00:00Z'}
            (root/'data/raw/manifest.jsonl').write_text('\n'.join(json.dumps(v) for v in [later,failed,row]))
            result=build_retrieval_index(root,{'records':[notice]})
            self.assertEqual(result['originals'][0]['first_retrieved_at'],'2026-12-08T02:07:10+01:00')

    def test_wrong_source_or_missing_integrity_is_not_retrieval_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);row,notice=self.setup_case(root)
            row['url']='https://www.maff.go.jp/other'
            (root/'data/raw/manifest.jsonl').write_text(json.dumps(row))
            with self.assertRaisesRegex(ValueError,'binding missing'):build_retrieval_index(root,{'records':[notice]})

    def test_actual_customs_record_has_december8_acquisition_no_dates_changed(self):
        root=Path(__file__).resolve().parents[1]
        updates=json.loads((root/'data/economic_updates.json').read_text())
        events=(root/'data/events.json').read_bytes()
        result=build_retrieval_index(root,updates)
        self.assertEqual(next(r for r in result['originals'] if r['source_url'].startswith('https://www.customs.go.jp/'))['first_retrieved_at'],'2026-12-08T02:07:10+01:00')
        self.assertEqual(events,(root/'data/events.json').read_bytes())
