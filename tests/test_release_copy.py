"""Explicit manifest selection, using local fixtures only."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from collectors.release_copy import snapshot_entries


class SnapshotSelectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);body=b'public fixture snapshot'
        self.sha=hashlib.sha256(body).hexdigest();self.name='data/raw/'+self.sha[:2]+'/'+self.sha
        self.path=self.root/self.name;self.path.parent.mkdir(parents=True);self.path.write_bytes(body)
        self.row={'path':self.name,'sha256':self.sha,'bytes':len(body),'url':'https://www.mod.go.jp/js/press/index.html','status':200}

    def select(self,row=None,tracked=()):
        return snapshot_entries(self.root,(json.dumps(row or self.row)+'\n').encode(),set(tracked))

    def test_only_manifest_references_and_digest_matching_content(self):
        (self.root/'unrelated-private.txt').write_text('not selected')
        selected=self.select();self.assertEqual([x[0] for x in selected],[self.name])
        self.assertEqual(selected[0][1],self.path.read_bytes())
        self.assertEqual(self.select(tracked=[self.name]),[])

    def test_missing_wrong_content_and_wrong_length_refused(self):
        original=self.path.read_bytes();self.path.unlink()
        with self.assertRaises(ValueError):self.select()
        self.path.write_bytes(b'x'*len(original))
        with self.assertRaises(ValueError):self.select()
        self.path.write_bytes(original)
        with self.assertRaises(ValueError):self.select(dict(self.row,bytes=len(original)+1))

    def test_escape_symlink_and_disallowed_url_refused(self):
        for path in ['../private.txt','/private.txt','data/raw/'+self.sha,'data/raw/xx/'+self.sha]:
            with self.assertRaises(ValueError):self.select(dict(self.row,path=path))
        body=self.path.read_bytes();outside=self.root/'outside';outside.write_bytes(body)
        self.path.unlink();self.path.symlink_to(outside)
        with self.assertRaises(ValueError):self.select()
        self.path.unlink();self.path.write_bytes(body)
        for url in ['https://example.com/source','https://www.mod.go.jp.example.com/x','https://user@www.mod.go.jp/x','http://www.mod.go.jp/x']:
            with self.assertRaises(ValueError):self.select(dict(self.row,url=url))
