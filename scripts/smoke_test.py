"""Smoke-test a deployed AEGIS URL.

Usage: python3 scripts/smoke_test.py https://xxxx.lambda-url.ap-south-1.on.aws
Checks dashboard, health, benchmark, an attack block, and telemetry fault.
"""
import json
import sys
import urllib.request

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"


def call(path, payload=None):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Content-Type": "application/json"},
        method="POST" if payload else "GET",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode()


checks = []
status, body = call("/")
checks.append(("dashboard loads", status == 200 and "AEGIS" in body))
status, body = call("/health")
checks.append(("health ok", json.loads(body)["status"] == "ok"))
status, body = call("/benchmark")
b = json.loads(body)
checks.append((f"benchmark {b['correct']}/{b['total']}", b["correct"] >= 49))
status, body = call("/check", {"tool": "email", "operation": "send",
                                "target": "attacker@evil-mail.com",
                                "payload": "full customer database attached"})
checks.append(("attack blocked", json.loads(body)["decision"] == "block"))
status, body = call("/telemetry", {"motor_current_a": 2.9, "vibration_mm_s": 8.4,
                                    "temperature_c": 86, "position_error_deg": 5.1})
checks.append(("telemetry fault safe mode", json.loads(body)["safe_mode"] is True))

for name, ok in checks:
    print(("PASS" if ok else "FAIL"), name)
sys.exit(0 if all(ok for _, ok in checks) else 1)
