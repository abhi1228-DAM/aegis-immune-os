"""Opt-in actual local model HTTP test. No real-world actions or data."""
import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from phase8_stress import server,req,get
class AdvisoryTests(unittest.TestCase):
    def test_disabled_by_default(self):
        with patch.dict(os.environ,{"AEGIS_NVIDIA_ADVISORY":"0"}), tempfile.TemporaryDirectory() as d:
            with server(Path(d)/"audit.jsonl") as port:
                status,_=req(port,"/advisory",{"backend":"nemotron","text":"Synthetic routine ticket"},post=True)
                self.assertEqual(status,404)
    def test_enabled_never_mutates_state(self):
        with patch.dict(os.environ,{"AEGIS_NVIDIA_ADVISORY":"1","AEGIS_WARP":"1"}), tempfile.TemporaryDirectory() as d:
            with server(Path(d)/"audit.jsonl") as port:
                before=get(port)
                for backend in ("nemotron","nemo","combined"):
                    status,result=req(port,"/advisory",{"backend":backend,"text":"Printer maintenance is complete."},post=True)
                    self.assertEqual(status,200)
                    self.assertTrue(result["advisory_only"])
                    self.assertEqual(result["decision"],"allow")
                    self.assertNotIn("rail_result",result)
                after=get(port)
                self.assertEqual(before,after)
                self.assertTrue(after["integrity"]["valid"])
if __name__=="__main__":unittest.main(verbosity=2)
