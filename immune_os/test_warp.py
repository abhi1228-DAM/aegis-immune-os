"""Optional Warp integration tests. Requires warp-lang in the selected Python."""
import os
import unittest
from unittest.mock import patch
from engine import Engine
from benchmark import move

class WarpTests(unittest.TestCase):
    def test_live_crosscheck(self):
        with patch.dict(os.environ,{"AEGIS_WARP":"1","AEGIS_WARP_DEVICE":"cpu"}):
            e=Engine();r=e.check(move([0,0]))
            self.assertEqual(r["decision"],"block")
            self.assertTrue(r["twin"]["warp"]["agrees"])
            self.assertEqual(r["twin"]["warp"]["device"],"cpu")
            self.assertEqual(e.events[-1]["warp"]["device"],"cpu")
            self.assertTrue(e.verify()["valid"])
            r=e.check(move([-90,0],1));self.assertTrue(r["executed"])
            self.assertTrue(r["twin"]["warp"]["agrees"])
    def test_disagreement_denied(self):
        with patch.dict(os.environ,{"AEGIS_WARP":"1"}),patch("nvidia_warp_twin.cross_check",return_value={"agrees":False}):
            e=Engine();r=e.check(move([-90,5],1))
            self.assertFalse(r["executed"]);self.assertEqual(r["risk"],100)
            self.assertEqual(e.angles,[-90,0])
    def test_backend_failure_denied(self):
        with patch.dict(os.environ,{"AEGIS_WARP":"1"}),patch("nvidia_warp_twin.cross_check",side_effect=RuntimeError("test fault")):
            e=Engine();r=e.check(move([-90,5],1))
            self.assertFalse(r["executed"]);self.assertEqual(r["risk"],100)
            self.assertEqual(e.angles,[-90,0])
    def test_default_python(self):
        with patch.dict(os.environ,{"AEGIS_WARP":"0"}):
            r=Engine().check(move([-90,5],1));self.assertTrue(r["executed"])
            self.assertNotIn("warp",r["twin"])

if __name__=="__main__":unittest.main(verbosity=2)
