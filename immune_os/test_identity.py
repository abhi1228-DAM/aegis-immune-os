import concurrent.futures,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from identity import Identity,key_path
from engine import Engine,MAX_PENDING
from phase8_stress import server,req
from benchmark import spend
class ApprovalTests(unittest.TestCase):
    def test_expiry(self):
        e=Engine()
        with patch("engine.time.monotonic",return_value=10):
            r=e.check(spend(7500))
            self.assertEqual(r["decision"],"approve");self.assertEqual(len(e.snapshot()["pending"]),1)
        with patch("engine.time.monotonic",return_value=311):
            self.assertEqual(e.snapshot()["pending"],[])
            self.assertEqual(e.approval(r["id"],True)["reason"],"Approval expired")
        self.assertEqual(e.spent,0)
    def test_capacity_and_rejection(self):
        e=Engine()
        ids=[e.check(spend(7500))["id"] for _ in range(MAX_PENDING)]
        self.assertEqual(e.check(spend(7500))["reason"],"Approval queue full; retry after operator review")
        self.assertFalse(e.approval(ids[0],False)["executed"])
        self.assertEqual(e.check(spend(7500))["decision"],"approve");self.assertEqual(e.spent,0)
    def test_concurrent_single_approval(self):
        e=Engine();r=e.check(spend(7500))
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            results=list(pool.map(lambda _:e.approval(r["id"],True),range(8)))
        self.assertEqual(sum(x["executed"] for x in results),1);self.assertEqual(e.spent,7500)
class IdentityTests(unittest.TestCase):
    def test_credential_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.jsonl";i=Identity(p)
            self.assertEqual(key_path(p).stat().st_mode&0o777,0o600)
            self.assertEqual(Identity(p).keys,i.keys)
            self.assertIsNone(i.authenticate("Bearer bogus"))
            os.chmod(key_path(p),0o644)
            with self.assertRaises(ValueError):Identity(p)
    def test_auth_boundary(self):
        with patch.dict(os.environ,{"AEGIS_AUTH":"1","AEGIS_ISOLATION":"0"}),tempfile.TemporaryDirectory() as d:
            p=Path(d)/"audit.jsonl"
            with server(p) as port:
                keys=json.loads(key_path(p).read_text())
                def call(path,data=None,role=None):
                    return req(port,path,data,post=data is not None,headers={"Authorization":"Bearer "+keys[role]} if role else {})
                self.assertEqual(call("/health")[0],200)
                for path,data in [("/state",None),("/verify",None),("/check",spend(7500)),("/kill",{"active":False}),("/approval",{"id":"x","accept":True}),("/isolated/check",{})]:
                    self.assertEqual(call(path,data)[0],401)
                    self.assertEqual(call(path,data,"finance-agent")[0],403)
                self.assertEqual(call("/agent/check",{},"operator")[0],403)
                self.assertEqual(call("/agent/check",{},"finance-agent")[0],503)
                status,r=call("/check",spend(7500),"operator")
                self.assertEqual(r["decision"],"approve")
                self.assertEqual(call("/approval",{"id":r["id"],"accept":True},"finance-agent")[0],403)
                self.assertTrue(call("/approval",{"id":r["id"],"accept":True},"operator")[1]["executed"])
                self.assertEqual(call("/state",role="operator")[1]["state"]["spent_cents"],7500)
    @unittest.skipUnless(os.getenv("AEGIS_TEST_DOCKER")=="1","Actual Docker opt-in")
    def test_role_bound_agent_docker(self):
        with patch.dict(os.environ,{"AEGIS_AUTH":"1","AEGIS_ISOLATION":"1"}),tempfile.TemporaryDirectory() as d:
            p=Path(d)/"audit.jsonl"
            with server(p) as port:
                keys=json.loads(key_path(p).read_text())
                def call(path,data,role):
                    return req(port,path,data,post=True,headers={"Authorization":"Bearer "+keys[role]})
                cases=[("ticket-agent",{"action":"read_ticket","payload":{"text":"Synthetic maintenance complete"}},"allow"),
                       ("ticket-agent",{"action":"spend","payload":{"cents":7500,"purpose":"Synthetic"}},"block"),
                       ("finance-agent",{"action":"spend","payload":{"cents":7500,"purpose":"Synthetic"}},"approve"),
                       ("ticket-agent",{"agent":"finance-agent","action":"spend","payload":{"cents":1,"purpose":"Synthetic"}},"block")]
                for role,proposal,expect in cases:
                    status,r=call("/agent/check",proposal,role);self.assertEqual(status,200);self.assertEqual(r["decision"],expect)
                call("/kill",{"active":True},"operator")
                status,r=call("/agent/check",cases[0][1],"ticket-agent");self.assertEqual(r["decision"],"block")
                _,s=req(port,"/state",headers={"Authorization":"Bearer "+keys["operator"]})
                self.assertEqual(s["pending"],[]);self.assertEqual(s["state"]["spent_cents"],0)
                self.assertTrue(s["integrity"]["valid"])
