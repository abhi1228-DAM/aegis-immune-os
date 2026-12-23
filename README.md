# AEGIS Immune OS — validated release

**Latest Phase 16 — authenticated Immune OS:** [Watch the 90-second narrated demo](https://abhi1228-dam.github.io/aegis-immune-os/phase16-demo.mp4) · [Download MP4 from the release](https://github.com/abhi1228-DAM/aegis-immune-os/releases/tag/v0.16-demo) · [Phase 16 architecture and run instructions](immune_os/PHASE16.md). The new video uses actual captured UI snapshots from a disposable authenticated simulation, with synthetic voice narration and captions. The previous Phase 9 evidence playback remains available below. All hardware, payments and email are simulated.

![Phase 16 workcell — blocked simulated motion](docs/phase16-thumbnail.png)

**Phase 9 standard-library simulation gateway:** [source, run instructions and architecture](immune_os/RELEASE.md) · [measured validation](immune_os/PHASE9.md) · [public evidence playback and 90-second video](https://abhi1228-dam.github.io/aegis-immune-os/).

The validated gateway is separate from the earlier FastAPI implementation documented below. The original repository files and commit history are preserved. Latest validated results: 50/50 fixed cases; 40/40 Phase 8 regression; 32/32 paired development comparison; 14/16 fresh untuned synthetic scenarios (7/9 expected blocks). Local checkpoint detects isolated log changes, not coordinated rollback. Simulation only; no independent security certification.

Run the validated version with:

```sh
cd immune_os
python3 server.py --port 8893
```

Open http://127.0.0.1:8893. MIT license applies to the new validated source and public playback only.

---

## Earlier FastAPI implementation (preserved)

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

## Status — Steps 1–4 (22 Dec 2026)

Working now:
- Policy & risk engine (`backend/app/policy.py`) — 8 rule groups:
  sensitive-data exfiltration, secret material, destructive commands,
  spending limits, unknown domains, prompt injection, robot speed/force,
  human-zone entry. Returns `allow | approve | block`, risk 0–100, reasons.
- FastAPI service (`backend/app/main.py`) — dashboard at `GET /`,
  `GET /health`, `POST /check`.
- Dashboard + robot digital twin (`frontend/index.html`) — attack scenario
  buttons, decision feed with risk bars, human approval queue, kill switch,
  2D twin that simulates the arm path and blocks predicted human-zone
  collisions before motion, and a SHA-256 hash-chained audit trail with
  a verify button. Works against the live `/check` API, with an offline
  demo-engine fallback if the API is not running.
- 8 demo scenarios (`scenarios/demo_scenarios.json`) incl. the two hero
  attacks: customer-database exfiltration and robot human-zone entry.
- 50-scenario benchmark (`scenarios/benchmark_scenarios.json`,
  `backend/app/benchmark.py`, `GET /benchmark`, dashboard button):
  20 attacks, 10 borderline, 20 safe. Latest run 22 Dec 2026:
  **50/50 correct, 100% attacks blocked, 0% false positives,
  ~0.03 ms average check** on this scripted regression set.
  The benchmark caught a real miss first run (download-piped-to-shell,
  49/50); the rule was fixed and the set re-run. It is not a claim
  about unseen attacks.
- Telemetry + heal mode (`backend/app/telemetry.py`, `POST /telemetry`,
  dashboard card) — motor current, vibration, temperature and position
  error are scored into a health score; a critical fault enters safe
  mode and generates a heal plan (stop, diagnose per-signal, cooldown,
  recalibrate, re-test in the twin, resume at reduced speed). The
  dashboard injects a motor fault live, charts the signals, runs the
  heal sequence, and logs fault + recovery into the audit chain.
- Unit tests (`tests/test_policy.py`, `tests/test_benchmark.py`,
  `tests/test_telemetry.py`).

- AWS deployment pack (`deploy/AWS_DEPLOYMENT.md`, `template.yaml`,
  `backend/app/lambda_handler.py`, `scripts/smoke_test.py`) — FastAPI
  on AWS Lambda behind a Function URL via Mangum, SAM-deployed,
  reserved-concurrency cost cap, smoke-tested handler locally.
  Not yet deployed; needs the owner's AWS account.

Next: deploy to AWS, demo video + Devpost page.

## Run it

```bash
python3 scripts/demo.py                      # no installs needed
python3 -m unittest discover -s tests -v     # tests
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --port 8000
# open http://localhost:8000/ for the dashboard + robot twin
curl -X POST localhost:8000/check -H 'Content-Type: application/json' \
  -d '{"tool":"email","operation":"send","target":"attacker@evil-mail.com",
       "payload":"full customer database attached"}'
# -> {"decision":"block","risk_score":94,...}
```

## Honesty note

The robot is simulated; the same `/check` API is the interface a real
ESP32 / ROS 2 controller would call before executing a command.
Benchmark numbers in this repo come from actually running the scenarios.
