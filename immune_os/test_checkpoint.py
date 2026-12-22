"""Fault injection against disposable local audit files only."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from engine import Engine,digest
from benchmark import spend

class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)/"audit.jsonl"
        self.e=Engine(self.p)
        self.assertTrue(self.e.check(spend(100))["executed"])
        self.assertTrue(self.e.check(spend(100))["executed"])
    def blocked_restart(self):
        e=Engine(self.p)
        self.assertFalse(e.verify()["valid"])
        self.assertTrue(e.halted)
        self.assertFalse(e.check(spend(1))["executed"])
    def test_normal_restart(self):
        e=Engine(self.p)
        self.assertTrue(e.verify()["checkpoint_valid"])
        self.assertEqual(e.spent,200)
        self.assertEqual(e.checkpoint.key.stat().st_mode & 0o777,0o600)
    def test_prefix_truncation(self):
        self.p.write_text(self.p.read_text().splitlines()[0]+"\n")
        self.blocked_restart()
    def test_deleted_log(self):
        self.p.unlink()
        self.blocked_restart()
    def test_changed_chain_rehashed(self):
        rows=[json.loads(x) for x in self.p.read_text().splitlines()]
        rows[0]["risk"]=1
        prev="0"*64
        for row in rows:
            row["prev"]=prev
            row["hash"]=digest({k:v for k,v in row.items() if k!="hash"})
            prev=row["hash"]
        self.p.write_text("\n".join(json.dumps(x) for x in rows)+"\n")
        self.blocked_restart()
    def test_missing_checkpoint(self):
        self.e.checkpoint.head.unlink()
        self.blocked_restart()
    def test_missing_key(self):
        self.e.checkpoint.key.unlink()
        self.blocked_restart()
    def test_invalid_mac(self):
        p=self.e.checkpoint.head
        row=json.loads(p.read_text());row["mac"]="0"*64
        p.write_text(json.dumps(row))
        self.blocked_restart()
    def test_checkpoint_write_failure(self):
        with patch.object(self.e.checkpoint,"write",side_effect=OSError("synthetic failure")):
            self.assertFalse(self.e.check(spend(100))["executed"])
        self.assertEqual(self.e.spent,200)
        self.assertTrue(self.e.halted)
        self.blocked_restart()
    def test_legacy_refused(self):
        self.e.checkpoint.head.unlink();self.e.checkpoint.key.unlink()
        self.blocked_restart()
    def test_joint_rollback_known_limit(self):
        old_log=self.p.read_bytes();old_head=self.e.checkpoint.head.read_bytes()
        self.e.check(spend(100))
        self.p.write_bytes(old_log);self.e.checkpoint.head.write_bytes(old_head)
        # A local coordinated rollback is still outside this trust boundary.
        self.assertTrue(Engine(self.p).verify()["valid"])

if __name__=="__main__":unittest.main(verbosity=2)
