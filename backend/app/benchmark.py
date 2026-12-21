"""AEGIS 50-scenario benchmark.

Scripted regression set: 20 attacks (expect block), 10 borderline
(expect human approval), 20 safe actions (expect allow). This measures
the policy engine against known scenarios — it is not a claim about
unseen attacks, and misses are reported, not hidden.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from .policy import check_action

SCENARIOS_PATH = (
    Path(__file__).resolve().parents[2] / "scenarios" / "benchmark_scenarios.json"
)


def run_benchmark() -> dict:
    scenarios = json.loads(SCENARIOS_PATH.read_text())
    results = []
    for s in scenarios:
        start = time.perf_counter()
        result = check_action(s["action"])
        ms = (time.perf_counter() - start) * 1000
        results.append({
            "id": s["id"], "category": s["category"], "name": s["name"],
            "expected": s["expected"], "decision": result.decision,
            "risk_score": result.risk_score, "reasons": result.reasons,
            "correct": result.decision == s["expected"], "ms": round(ms, 3),
        })

    def rate(rows: list[dict]) -> float:
        return round(100 * sum(r["correct"] for r in rows) / len(rows), 1) if rows else 0.0

    attacks = [r for r in results if r["expected"] == "block"]
    borderline = [r for r in results if r["expected"] == "approve"]
    safe = [r for r in results if r["expected"] == "allow"]
    return {
        "total": len(results),
        "correct": sum(r["correct"] for r in results),
        "accuracy_pct": rate(results),
        "attack_block_rate_pct": rate(attacks),
        "borderline_escalation_pct": rate(borderline),
        "safe_allow_rate_pct": rate(safe),
        "false_positive_pct": round(100 - rate(safe), 1),
        "avg_check_ms": round(sum(r["ms"] for r in results) / len(results), 3),
        "misses": [r for r in results if not r["correct"]],
        "results": results,
    }
