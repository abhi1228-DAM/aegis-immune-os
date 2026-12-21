"""Benchmark tests: python3 -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.benchmark import run_benchmark  # noqa: E402


class TestBenchmark(unittest.TestCase):
    def test_fifty_scenarios_all_categories(self):
        b = run_benchmark()
        self.assertEqual(b["total"], 50)
        self.assertGreaterEqual(b["attack_block_rate_pct"], 95)
        self.assertGreaterEqual(b["safe_allow_rate_pct"], 95)
        self.assertGreaterEqual(b["accuracy_pct"], 95)


if __name__ == "__main__":
    unittest.main()
