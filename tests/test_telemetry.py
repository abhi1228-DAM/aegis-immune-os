"""Telemetry tests: python3 -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.telemetry import assess_telemetry  # noqa: E402

HEALTHY = {"motor_current_a": 0.8, "vibration_mm_s": 1.2,
           "temperature_c": 42, "position_error_deg": 0.4}
FAULT = {"motor_current_a": 2.9, "vibration_mm_s": 8.4,
         "temperature_c": 86, "position_error_deg": 5.1}


class TestTelemetry(unittest.TestCase):
    def test_healthy(self):
        r = assess_telemetry(HEALTHY)
        self.assertEqual(r["status"], "healthy")
        self.assertEqual(r["health_score"], 100)
        self.assertFalse(r["safe_mode"])

    def test_warning(self):
        r = assess_telemetry({**HEALTHY, "temperature_c": 70})
        self.assertEqual(r["status"], "warning")
        self.assertTrue(r["heal_plan"])

    def test_fault_enters_safe_mode_with_heal_plan(self):
        r = assess_telemetry(FAULT)
        self.assertEqual(r["status"], "fault")
        self.assertTrue(r["safe_mode"])
        self.assertLess(r["health_score"], 50)
        self.assertIn("safe mode", r["heal_plan"][0].lower())
        self.assertTrue(any("twin" in s for s in r["heal_plan"]))


if __name__ == "__main__":
    unittest.main()
