import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from collectors.home_updates import build_home_updates
from collectors.textutil import clip, extract_main_text


class HomeUpdatesTests(unittest.TestCase):
    repo=Path(__file__).resolve().parents[1]

    def build(self,root,events=None):
        return build_home_updates(root,events or json.loads((root/'data/events.json').read_text()),json.loads((root/'data/economic_updates.json').read_text()))

    def test_actual_snapshots_and_list_notice_have_separate_exact_first_times(self):
        all_rows=self.build(self.repo)['records']
        self.assertEqual(all_rows[0]['reference']['id'],'taiwan-mof-exports-202611')
        self.assertEqual(all_rows[0]['first_retrieved_at'],'2026-12-09T20:05:14+01:00')
        self.assertIsNone(all_rows[0]['record_date'])
        result=all_rows[1:]
        self.assertEqual([r['kind'] for r in result],['official_notice','page_snapshot','page_snapshot'])
        self.assertEqual([r['first_retrieved_at'] for r in result],['2026-12-08T02:07:10+01:00','2026-12-05T17:44:31+01:00','2026-12-05T17:44:21+01:00'])
        self.assertEqual([r['reference']['id'] for r in result[1:]],['2ce3b318b03f2c25','52b369eb14f6e145'])

    def test_earlier_failure_later_refetch_and_unpublished_original_never_bump_or_add(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'site';shutil.copytree(self.repo,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
            before=self.build(root);path=root/'data/raw/manifest.jsonl'
            lines=[json.loads(x) for x in path.read_text().splitlines()]
            old=next(x for x in lines if x.get('sha256')==before['records'][0]['original_sha256'])
            lines.extend([{**old,'status':503,'fetched_at_utc':'2026-12-01T00:00:00Z'},
                          {**old,'fetched_at_utc':'2026-12-10T00:00:00Z'},
                          {**old,'sha256':'f'*64,'fetched_at_utc':'2026-12-10T01:00:00Z'}])
            path.write_text('\n'.join(json.dumps(x) for x in lines)+'\n')
            self.assertEqual(self.build(root),before)

    def test_unbound_record_has_neutral_date_without_claiming_publication_or_absent_retrieval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'site';shutil.copytree(self.repo,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
            path=root/'content/home_updates.json';spec=json.loads(path.read_text());spec['records']=[spec['records'][1]];spec['records'][0]['original_sha256']=None;path.write_text(json.dumps(spec))
            value=self.build(root)['records'][0]
            self.assertIsNone(value['first_retrieved_at']);self.assertEqual(value['date_basis'],'record_date');self.assertEqual(value['record_date'],'2026-12-05')
            self.assertNotIn('published_at',value)

    def test_wrong_published_reference_hash_quote_and_unreviewed_raw_are_rejected(self):
        for change in ('reference','hash','quote'):
            with self.subTest(change=change),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)/'site';shutil.copytree(self.repo,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
                path=root/'content/home_updates.json';spec=json.loads(path.read_text());spec['records']=[spec['records'][1]]
                events=json.loads((root/'data/events.json').read_text())
                if change=='reference':spec['records'][0]['reference']['id']='not-published'
                elif change=='hash':spec['records'][0]['original_sha256']='a'*64
                else:
                    event=next(r for r in events['events'] if r['id']==spec['records'][0]['reference']['id']);event['sources'][0]['quote']='different exact content'
                path.write_text(json.dumps(spec))
                with self.assertRaises((ValueError,OSError)):self.build(root,events)

    def test_another_published_official_source_needs_no_hardcoded_customs_url(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);body='<main>公開済みの経済政策に関する告知。</main>'.encode();digest=hashlib.sha256(body).hexdigest()
            raw=root/'data/raw'/digest[:2]/digest;raw.parent.mkdir(parents=True);raw.write_bytes(body)
            url='https://www.mof.gov.tw/reviewed-fixture';quote=clip(extract_main_text(body.decode()),800)
            row={'url':url,'sha256':digest,'status':200,'bytes':len(body),'path':str(raw.relative_to(root)),'fetched_at_utc':'2026-12-07T10:00:00Z'}
            (root/'data/raw/manifest.jsonl').write_text(json.dumps(row)+'\n');(root/'content').mkdir()
            record={'id':'already-published-fixture','status':'approved','occurred_at':'2026-12-07','title':{'ja':'経済政策の告知','zh-Hant':'經濟政策公告','en':'Economic policy notice'},'sources':[{'role':'primary','url':url,'quote':quote}]}
            spec={'schema_version':1,'records':[{'reference':{'kind':'event','id':record['id']},'kind':'official_notice','source_url':url,'original_sha256':digest,'encoding':'utf-8'}]}
            (root/'content/home_updates.json').write_text(json.dumps(spec))
            value=build_home_updates(root,{'events':[record]},None)['records'][0]
            self.assertEqual(value['source_url'],url);self.assertEqual(value['first_retrieved_at'],'2026-12-07T11:00:00+01:00')
            with self.assertRaisesRegex(ValueError,'not a published event'):build_home_updates(root,{'events':[]},None)
