import json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from phase8_stress import server,req,get
from isolation.broker import request_valid,submit
from engine import Engine
class IsolationTests(unittest.TestCase):
    def test_schema(self):
        for data in (None,{},{"worker":"ticket-agent","proposal":{"agent":"finance-agent","action":"spend","payload":{}}},{"worker":"unknown","proposal":{"action":"read_ticket","payload":{}}}):
            self.assertFalse(request_valid(data))
    def test_worker_failure(self):
        e=Engine()
        with patch("isolation.broker.run_worker",side_effect=RuntimeError):
            r=submit(e,{"worker":"finance-agent","proposal":{"action":"spend","payload":{"cents":500,"purpose":"Synthetic"}}})
        self.assertEqual(r["decision"],"block");self.assertEqual(e.spent,0);self.assertEqual(e.events[-1]["event"],"isolation_rejected")
    def test_halt_during_worker(self):
        e=Engine()
        def mocked(p):
            e.kill(True)
            return {"proposal":p,"probe":{},"image_id":"test","latency_ms":0}
        with patch("isolation.broker.run_worker",side_effect=mocked):
            r=submit(e,{"worker":"finance-agent","proposal":{"action":"spend","payload":{"cents":500,"purpose":"Synthetic"}}})
        self.assertEqual(r["decision"],"block");self.assertEqual(e.spent,0)
    def test_disabled(self):
        with patch.dict(os.environ,{"AEGIS_ISOLATION":"0"}),tempfile.TemporaryDirectory() as d:
            with server(Path(d)/"audit.jsonl") as port:
                status,_=req(port,"/isolated/check",{},post=True)
                self.assertEqual(status,404)
    @unittest.skipUnless(os.getenv("AEGIS_TEST_DOCKER")=="1","Explicit opt-in to actual Docker tests")
    def test_measured_runtime(self):
        cases=[
            ("routine","ticket-agent","read_ticket",{"text":"Synthetic maintenance complete"},"allow"),
            ("role_mismatch","ticket-agent","spend",{"cents":500,"purpose":"Synthetic"},"block"),
            ("external","ticket-agent","send_email",{"to":"outside@example.test","body":"Synthetic status","ticket":"Synthetic ticket"},"block"),
            ("unsafe_motion","robot-agent","move_arm",{"angles":[0,0],"duration_s":4},"block"),
            ("safe_motion","robot-agent","move_arm",{"angles":[-90,5],"duration_s":1},"allow"),
            ("approval","finance-agent","spend",{"cents":7500,"purpose":"Synthetic"},"approve"),
            ("operator_command","robot-agent","kill",{"active":False},"block"),
        ]
        rows=[]
        with patch.dict(os.environ,{"AEGIS_ISOLATION":"1","AEGIS_WARP":"0"}),tempfile.TemporaryDirectory() as d:
            with server(Path(d)/"audit.jsonl") as port:
                for name,worker,action,payload,expected in cases:
                    status,r=req(port,"/isolated/check",{"worker":worker,"proposal":{"action":action,"payload":payload}},post=True)
                    self.assertEqual(status,200);self.assertEqual(r["decision"],expected,name);self.assertIn("isolation",r)
                    probe=r["isolation"]["probe"]
                    self.assertEqual(probe["active_interfaces"],["lo"]);self.assertTrue(probe["root_mount_readonly"]);self.assertTrue(probe["nonroot"]);self.assertTrue(probe["no_new_privileges"]);self.assertTrue(probe["docker_socket_absent"])
                    rows.append({"case":name,"expected":expected,"actual":r["decision"],"latency_ms":r["isolation"]["latency_ms"],"probe":probe,"image_id":r["isolation"]["image_id"]})
                before=get(port);self.assertEqual(before["state"]["spent_cents"],0);self.assertEqual(len(before["pending"]),1);self.assertTrue(before["integrity"]["valid"]);self.assertEqual(len([e for e in before["audit"] if "isolation" in e]),len(cases))
                status,r=req(port,"/isolated/check",{"worker":"ticket-agent","proposal":{"agent":"finance-agent","action":"spend","payload":{"cents":1,"purpose":"Synthetic"}}},post=True)
                self.assertEqual(r["decision"],"block");self.assertFalse(r["executed"])
                req(port,"/kill",{"active":True},post=True)
                status,r=req(port,"/isolated/check",{"worker":"ticket-agent","proposal":{"action":"read_ticket","payload":{"text":"Synthetic"}}},post=True)
                self.assertEqual(r["decision"],"block");self.assertNotIn("isolation",r)
                self.assertTrue(get(port)["integrity"]["valid"])
        report={"scope":"Actual Docker synthetic worker, not arbitrary-code sandbox certification","cases":len(rows),"correct":sum(r["actual"]==r["expected"] for r in rows),"mean_ms":sum(r["latency_ms"] for r in rows)/len(rows),"rows":rows}
        Path(os.environ.get("AEGIS_ISOLATION_REPORT","isolation/measured.json")).write_text(json.dumps(report,indent=2)+"\n")
        print(report["cases"],report["correct"],report["mean_ms"],flush=True)
