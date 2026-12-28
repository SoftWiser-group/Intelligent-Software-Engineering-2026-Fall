"""Set RTK_CONTRACT_RESULTS to a completed run for saved-evidence CLI tests."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

@unittest.skipUnless(os.environ.get('RTK_CONTRACT_RESULTS'),'requires a completed run')
class AuditCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)/'evidence'
        original=Path(os.environ['RTK_CONTRACT_RESULTS']).absolute()
        shutil.copytree(original,cls.root,ignore=shutil.ignore_patterns('workspace','outside','bin','tee','*.db','*.db-shm','*.db-wal'))
        cls.cli=Path(__file__).with_name('contract.py').absolute()
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def audit(self,arm='candidate'):
        return subprocess.run([sys.executable,str(self.cli),'audit',str(self.root),'--arm',arm],capture_output=True,text=True)
    def test_valid_candidate_and_junit(self):
        r=self.audit();self.assertEqual(r.returncode,0,r.stderr)
        x=ET.parse(self.root/'junit-candidate.xml').getroot()
        self.assertEqual(x.attrib['failures'],'0');self.assertEqual(x.attrib['errors'],'0')
    def test_known_old_drift_fails_ci(self):
        r=self.audit('baseline');self.assertEqual(r.returncode,1,r.stderr)
        self.assertGreater(json.loads(r.stdout)['failures'],0)
    def test_missing_observation_is_evidence_error(self):
        f=next((self.root/'runs').glob('*/candidate/observed/observation.json'));saved=f.read_bytes();f.unlink()
        try:self.assertEqual(self.audit().returncode,2)
        finally:f.write_bytes(saved)
    def test_changed_log_is_evidence_error(self):
        f=next((self.root/'runs').glob('*/candidate/plain/stdout.bin'));saved=f.read_bytes();f.write_bytes(saved+b'changed')
        try:self.assertEqual(self.audit().returncode,2)
        finally:f.write_bytes(saved)
    def test_missing_integrity_entry_is_evidence_error(self):
        f=self.root/'evidence-hashes.json';saved=f.read_bytes();data=json.loads(saved);del data['results.json'];f.write_text(json.dumps(data))
        try:self.assertEqual(self.audit().returncode,2)
        finally:f.write_bytes(saved)

if __name__=='__main__':unittest.main()
