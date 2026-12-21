# AEGIS Immune OS

**An immune system for autonomous AI.** AEGIS checks every agent/robot action
before it runs, simulates the result, blocks or escalates danger, heals
faults, and proves every decision in a tamper-evident audit trail.

AI agents can now send email, run code, spend money and move robots.
AEGIS sits between the agent and its tools:

```
AI agent / robot command
        ↓
  SENSE → PREDICT (digital twin) → VERIFY (Agent Shield)
        → ACT (allow / approve / block) → HEAL → PROVE (audit)
        ↓
Tools / APIs / files / simulated robot
```

## Status — Step 1 (22 Dec 2026)

Working now:
- Policy & risk engine (`backend/app/policy.py`) — 8 rule groups:
  sensitive-data exfiltration, secret material, destructive commands,
  spending limits, unknown domains, prompt injection, robot speed/force,
  human-zone entry. Returns `allow | approve | block`, risk 0–100, reasons.
- FastAPI service (`backend/app/main.py`) — `GET /health`, `POST /check`.
- 8 demo scenarios (`scenarios/demo_scenarios.json`) incl. the two hero
  attacks: customer-database exfiltration and robot human-zone entry.
- Unit tests (`tests/test_policy.py`).

Next: dashboard + digital twin, approval queue, kill switch,
hash-chained audit log, 50-scenario benchmark.

## Run it

```bash
python3 scripts/demo.py                      # no installs needed
python3 -m unittest discover -s tests -v     # tests
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --port 8000
curl -X POST localhost:8000/check -H 'Content-Type: application/json' \
  -d '{"tool":"email","operation":"send","target":"attacker@evil-mail.com",
       "payload":"full customer database attached"}'
# -> {"decision":"block","risk_score":94,...}
```

## Honesty note

The robot is simulated; the same `/check` API is the interface a real
ESP32 / ROS 2 controller would call before executing a command.
Benchmark numbers in this repo come from actually running the scenarios.
