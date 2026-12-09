"""0133 regressions exercise repository production functions and publish output."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from collectors import daily_checks as checks
from collectors import publish as publisher
from test_daily_checks import packet


def proof():
    return {"status":"verified","execution_status":"verified","finished_at":"2026-12-08T12:00:00+01:00",
            "run_reference":"a"*64,"response_digest":"b"*64,"confirmed_sources":list(checks.SCOPE)}


def facts(record):
    return {key:value for key,value in record.items() if key not in {"confirmation","confirmed_sources"}}


class RetainedChecksTests(unittest.TestCase):
    def make_record(self, root):
        source=packet(root/'packet',failed=('china_mofcom',))
        checks.record_completion(source,source/'completion.json',checked_at='2026-12-08T10:30:00Z',context='recorded_batch')
        return source,checks.read_run(source)

    def test_callback_cannot_forge_zero_or_mutate_facts_coverage_or_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,record=self.make_record(Path(tmp));before=copy.deepcopy(record)
            class Callback:
                def revalidate(self, value):
                    value.update(state='no_new_information',day='2026-12-10',checked_sources=list(checks.SCOPE),
                                 source_results=[],batch_day='2026-12-10',reviewed_at='2026-12-10T12:00:00+01:00')
                    value['confirmation']=proof()
                    return value
            result=checks.revalidate_retained(record,Callback())
            self.assertEqual(record,before)
            self.assertEqual(facts(result),facts(before));self.assertEqual(result['state'],'partial')
            self.assertEqual(result['confirmed_sources'],list(checks.SCOPE[:-1]))

    def test_invalid_lookup_never_changes_any_fact(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,record=self.make_record(Path(tmp))
            variants=[{}, {'record_id':'wrong','confirmation':proof()},
                      {**record,'confirmation':{**proof(),'finished_at':'2026-12-09T12:00:00+01:00'}},
                      {**record,'confirmation':{**proof(),'run_reference':'unverified'}},
                      {**record,'confirmation':{**proof(),'confirmed_sources':['china_mofcom','china_mofcom']}}]
            for value in variants:
                class Callback:
                    def revalidate(self, _):return value
                result=checks.revalidate_retained(record,Callback())
                self.assertEqual(facts(result),facts(record));self.assertEqual(result['confirmation']['status'],'none')
            class Broken:
                def revalidate(self,value):raise RuntimeError('isolated callback failure')
            self.assertEqual(facts(checks.revalidate_retained(record,Broken())),facts(record))

    def test_actual_publisher_retains_partial_and_deduplicates_confirmation_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);source,record=self.make_record(folder)
            site=folder/'site';shutil.copytree(Path(__file__).resolve().parents[1],site,ignore=shutil.ignore_patterns('.git','__pycache__'))
            (site/'data/daily_checks.json').write_text(json.dumps({'schema_version':2,'timezone':'Europe/Zurich','scope':list(checks.SCOPE),'records':[record]}))
            anchor=(site/'data/scores.json').read_bytes()
            class Callback:
                def revalidate(self,value):return {**value,'state':'no_new_information','source_results':[], 'day':'2099-01-01','confirmation':proof()}
            with patch.object(publisher,'ROOT',site),patch.object(publisher,'DATA',site/'data'):
                publisher.publish(run_verifier=Callback())
                retained=json.loads((site/'data/daily_checks.json').read_text())['records']
                self.assertEqual(len(retained),1);self.assertEqual(facts(retained[0]),facts(record))
                checks_dir=folder/'checks';checks_dir.mkdir();shutil.copytree(source,checks_dir/'same')
                publisher.publish(check_runs=checks_dir)
                merged=json.loads((site/'data/daily_checks.json').read_text())['records']
                self.assertEqual(len(merged),1);self.assertEqual(merged[0]['record_id'],record['record_id'])
                self.assertEqual(merged[0]['state'],'partial')
                publisher.publish()
                again=json.loads((site/'data/daily_checks.json').read_text())['records']
                self.assertEqual(again[0]['state'],'partial');self.assertEqual(again[0]['source_results'],record['source_results'])
                self.assertEqual((site/'data/scores.json').read_bytes(),anchor)

    def test_changed_and_failed_same_source_preserve_both_counters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=packet(Path(tmp)/'mixed')
            batch=json.loads((root/'batch.json').read_text());receipt=json.loads((root/'receipt.json').read_text())
            name='japan_customs';source=next(s for s in batch['sources'] if s['collector']==name)
            row=next(s for s in receipt['sources'] if s['collector']==name)
            row['collection_state']='partial';row['originals'][0]['comparison']['state']='changed'
            failed={**source['requests'][0],'url':'https://www.customs.go.jp/isolated-failed','status':503,'error':'isolated unavailable'}
            source['requests'].append(failed)
            (root/'batch.json').write_text(json.dumps(batch));(root/'receipt.json').write_text(json.dumps(receipt))
            result,_=checks.verify_packet(root);actual=next(s for s in result['source_results'] if s['source']==name)
            self.assertEqual(actual['category'],'unavailable');self.assertEqual(actual['changed_originals'],1)
            self.assertEqual(actual['failed_requests'],1);self.assertFalse(actual['complete'])
