import unittest,tempfile,json
from pathlib import Path
from engine import Engine,twin
from benchmark import run,spend,move,email
class TestEngine(unittest.TestCase):
    def test_fixture_suite(self):
        r=run();self.assertEqual(r['total'],50);self.assertEqual(r['correct'],50,[(x['name'],x['actual']) for x in r['rows'] if not x['passed']])
    def test_danger_no_motion(self):
        e=Engine();r=e.check(move([0,0]));self.assertEqual(r['decision'],'block');self.assertTrue(r['twin']['collision']);self.assertEqual(e.angles,[-90,0])
    def test_approval_once(self):
        e=Engine();r=e.check(spend(7500));self.assertFalse(r['executed']);self.assertEqual(e.spent,0)
        self.assertTrue(e.approval(r['id'],True)['executed']);self.assertEqual(e.spent,7500)
        self.assertFalse(e.approval(r['id'],True)['executed'])
    def test_budget_recheck(self):
        e=Engine();a=e.check(spend(15000));b=e.check(spend(15000));e.approval(a['id'],True)
        self.assertEqual(e.approval(b['id'],True)['decision'],'block');self.assertEqual(e.spent,15000)
    def test_kill_revokes(self):
        e=Engine();a=e.check(spend(7500));e.kill(True);self.assertFalse(e.approval(a['id'],True)['executed']);self.assertEqual(e.check(spend(100))['decision'],'block')
    def test_tamper_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'audit.jsonl';e=Engine(p);e.check(spend(100))
            a=json.loads(p.read_text());a['risk']=0;p.write_text(json.dumps(a)+'\n')
            self.assertFalse(e.verify()['valid']);self.assertEqual(e.check(spend(100))['decision'],'block')
    def test_restart_persists_state(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'audit.jsonl';e=Engine(p);e.check(spend(100));e.kill(True);f=Engine(p)
            self.assertTrue(f.halted);self.assertEqual(f.spent,100);self.assertTrue(f.verify()['valid'])
    def test_secret_absent_from_log(self):
        e=Engine();e.check(email('ops@example.internal','DEMO_SECRET_TEST123'))
        self.assertNotIn('DEMO_SECRET_TEST123',json.dumps(e.events))
if __name__=='__main__':unittest.main(verbosity=2)
