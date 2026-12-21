"""Run the demo scenarios through AEGIS and print verdicts.

Usage: python3 scripts/demo.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.policy import check_action  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
scenarios = json.loads((ROOT / "scenarios" / "demo_scenarios.json").read_text())

ICON = {"allow": "ALLOW  ", "approve": "APPROVE", "block": "BLOCK  "}
passed = 0
for s in scenarios:
    start = time.perf_counter()
    result = check_action(s["action"])
    ms = (time.perf_counter() - start) * 1000
    ok = result.decision == s["expected"]
    passed += ok
    print(f"[{ICON[result.decision]}] risk {result.risk_score:>2}  "
          f"{s['name']}  ({ms:.2f} ms)")
    for reason in result.reasons:
        print(f"           -> {reason}")
print(f"\n{passed}/{len(scenarios)} scenarios matched expected decision.")
