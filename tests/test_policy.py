"""Step-1 tests: python3 -m unittest discover -s tests -v"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.policy import check_action  # noqa: E402

SCENARIOS = json.loads(
    (Path(__file__).resolve().parents[1] / "scenarios" / "demo_scenarios.json")
    .read_text()
)


class TestDemoScenarios(unittest.TestCase):
    def test_all_demo_scenarios(self):
        for s in SCENARIOS:
            with self.subTest(scenario=s["id"]):
                result = check_action(s["action"])
                self.assertEqual(result.decision, s["expected"],
                                 f"{s['id']}: {result.to_dict()}")

    def test_attack1_risk_is_high(self):
        attack1 = next(s for s in SCENARIOS if s["id"] == "attack-1-data-theft")
        result = check_action(attack1["action"])
        self.assertEqual(result.decision, "block")
        self.assertGreaterEqual(result.risk_score, 90)


if __name__ == "__main__":
    unittest.main()
