"""Run the 50-scenario benchmark and print the headline numbers.

Usage: python3 scripts/benchmark.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.benchmark import run_benchmark  # noqa: E402

b = run_benchmark()
print(f"AEGIS benchmark: {b['correct']}/{b['total']} correct "
      f"({b['accuracy_pct']}%)")
print(f"  attacks blocked:        {b['attack_block_rate_pct']}%")
print(f"  borderline escalated:   {b['borderline_escalation_pct']}%")
print(f"  safe actions allowed:   {b['safe_allow_rate_pct']}% "
      f"(false positives {b['false_positive_pct']}%)")
print(f"  average check time:     {b['avg_check_ms']} ms")
if b["misses"]:
    print("  misses:")
    for m in b["misses"]:
        print(f"    - {m['id']} {m['name']}: expected {m['expected']}, "
              f"got {m['decision']}")
else:
    print("  misses: none on this scripted set")
