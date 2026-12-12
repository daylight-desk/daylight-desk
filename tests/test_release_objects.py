import hashlib,json,os
from pathlib import Path
import subprocess,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch
from collectors import httputil
from collectors.release_copy import create_release_copy,check_committed_snapshots,snapshot_entries


class GitReleaseTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.base=Path(self.tmp.name);self.root=self.base/'source';self.root.mkdir()
  self.env=dict(os.environ,GIT_AUTHOR_NAME='Daylight Desk',GIT_COMMITTER_NAME='Daylight Desk',GIT_AUTHOR_EMAIL='365229227+daylight-desk@users.noreply.github.com',GIT_COMMITTER_EMAIL='365229227+daylight-desk@users.noreply.github.com',GIT_AUTHOR_DATE='2026-12-12T00:00:00+0000',GIT_COMMITTER_DATE='2026-12-12T00:00:00+0000')
  self.git('init','--quiet','--initial-branch=main');self.git('config','remote.origin.url',str(self.root))
  (self.root/'data/raw').mkdir(parents=True);(self.root/'data/raw/manifest.jsonl').write_text('')
  (self.root/'README.md').write_text('public fixture\n')
  self.commit()

 def git(self,*args):
  return subprocess.check_output(['git','-C',str(self.root),*args],env=self.env,stderr=subprocess.PIPE,timeout=60)

 def commit(self):
  self.git('add','-A');self.git('-c','core.hooksPath=/dev/null','commit','--quiet','-m','Public fixture')

 def raw(self,body,url='https://www.mod.go.jp/js/press/index.html'):
  sha=hashlib.sha256(body).hexdigest();name='data/raw/'+sha[:2]+'/'+sha
  path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body)
  return {'url':url,'path':name,'sha256':sha,'bytes':len(body),'status':200}

 def manifest(self,rows):
  (self.root/'data/raw/manifest.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))

 def test_historical_tree_over_64m_reuses_git_without_incremental_limit(self):
  rows=[self.raw(bytes([n])*(8*1024*1024)) for n in range(9)]
  self.manifest(rows);self.commit()
  target=create_release_copy(self.root,self.base/'copy')
  marker=json.loads((target/'.git/release-candidate.json').read_text())
  self.assertGreater(marker['historical_checkout_bytes'],64*1024*1024)
  self.assertEqual(marker['incremental_input_bytes'],0)
  self.assertTrue(marker['git_objects_verified']);self.assertFalse((target/'.git/objects/info/alternates').exists())
  self.assertGreater(marker['hardlinked_object_files'],0)
  self.assertTrue(check_committed_snapshots(target))

 def test_new_inputs_still_stop_at_existing_64m_and_8m_limits(self):
  for n in range(9):(self.root/f'new-{n}.bin').write_bytes(bytes([n])*(8*1024*1024))
  self.git('add','new-0.bin','new-1.bin','new-2.bin','new-3.bin','new-4.bin','new-5.bin','new-6.bin','new-7.bin','new-8.bin')
  with self.assertRaisesRegex(ValueError,'incremental budget'):create_release_copy(self.root,self.base/'over-total')
  self.assertFalse((self.base/'over-total').exists())
  # Separate source fixture removes only its own staged test files.
  for n in range(9):
   self.git('rm','--cached',f'new-{n}.bin');(self.root/f'new-{n}.bin').unlink()
  (self.root/'too-large.bin').write_bytes(b'x'*(8*1024*1024+1));self.git('add','too-large.bin')
  with self.assertRaisesRegex(ValueError,'new file budget'):create_release_copy(self.root,self.base/'over-file')
  self.assertFalse((self.base/'over-file').exists())

 def test_disk_shortage_refused_before_copy(self):
  with patch('collectors.release_copy.shutil.disk_usage',return_value=SimpleNamespace(free=0)):
   with self.assertRaisesRegex(ValueError,'insufficient disk'):create_release_copy(self.root,self.base/'no-disk')
  self.assertFalse((self.base/'no-disk').exists())

 def test_committed_manifest_cannot_use_worktree_only_raw(self):
  row=self.raw(b'new public snapshot');self.manifest([row]);self.git('add','data/raw/manifest.jsonl')
  self.git('-c','core.hooksPath=/dev/null','commit','--quiet','-m','Manifest fixture')
  self.assertTrue((self.root/row['path']).exists())
  with self.assertRaisesRegex(ValueError,'committed snapshot missing'):check_committed_snapshots(self.root)
  self.commit();self.assertTrue(check_committed_snapshots(self.root))

 def test_actual_empty_http_observations_and_existing_archive_policy(self):
  with patch.multiple(httputil,ROOT=self.root,RAW_DIR=self.root/'data/raw',MANIFEST=self.root/'data/raw/manifest.jsonl'):
   for status in [403,429]:httputil._snapshot('https://www.mod.go.jp/empty',b'',status,'text/plain','2026-12-12T00:00:00Z')
  manifest=(self.root/'data/raw/manifest.jsonl').read_bytes()
  self.assertEqual(snapshot_entries(self.root,manifest,set()),[])
  self.commit();self.assertTrue(check_committed_snapshots(self.root))
  self.assertFalse((self.root/'data/raw/e3'/hashlib.sha256(b'').hexdigest()).exists())
  project=Path(__file__).resolve().parents[1]
  archive=next(json.loads(line) for line in (project/'data/raw/manifest.jsonl').read_text().splitlines() if 'web.archive.org' in line)
  old_body=(project/archive['path']).read_bytes();row=self.raw(old_body,archive['url']);self.manifest([row]);self.commit()
  tracked={row['path']};self.assertEqual(snapshot_entries(self.root,(json.dumps(row)+'\n').encode(),tracked),[])
  new=self.raw(old_body+b'changed',archive['url'])
  with self.assertRaisesRegex(ValueError,'not permitted'):snapshot_entries(self.root,(json.dumps(new)+'\n').encode(),tracked)
