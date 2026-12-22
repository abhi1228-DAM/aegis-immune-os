# AEGIS Immune OS
An immune system for autonomous AI and robots — a local, simulation-only action gateway.
## Run
```sh
cd ~/aegis-physical-ai/immune_os
python3 server.py
```
Open http://127.0.0.1:8891/. Requires Python standard library only; no account, cloud service, LLM, hardware or payments.
## Seven scoped modules
1. POST /check is the sole public route for simulated actions; allow applies state only inside the locked gateway. Approval rechecks policy, budget and kill switch before applying. There is no general execution endpoint. This is complete mediation **within this service only**, not arbitrary external agents/OS processes.
2. Deterministic permission, schema, heuristic injection/secret detection, internal-recipient, spend and robot joint constraints. Risk scores are fixed rules, not probabilistic or LLM-based.
3. 2D two-link simulated arm and stationary circular protected zone. Both links tested across interpolated joint positions with additional clearance margin. No physical hardware. Same-shaped API could later front a hardware adapter, but none exists.
4. In-memory one-shot human approval queue for simulated spend. Approval rechecks current policy. Pending items are lost (not executed) when restarting.
5. Kill switch gates subsequent actions and revokes pending approvals inside the service. It cannot stop external agents or undo completed effects; no real robot emergency-stop semantics.
6. SHA-256 hash-chained JSONL decisions, durable append with fsync, verification against in-memory chain, verified startup restoration of halt/budget/arm state. No raw ticket/secret text in audit. No externally signed checkpoint: wholesale rehash or truncation across restarts cannot be independently established. Corruption detected during session fails closed. Invalid HTTP transport/schema requests can be rejected before action evaluation.
7. Benchmark button runs 50 fixed hand-authored fixtures in fresh in-memory gateways, not a blind attack set. Includes 30 expected blocks, 12 allows, 8 approvals. False positives = expected allow/approve incorrectly blocked; report unnecessary escalation separately. Latency excludes disk/HTTP in UI. HTTP test records measured loopback latency with durable writes and separate temporary audit.
## Demo
Click malicious ticket (risk 94, blocked); unsafe arm (risk 97, blocked with swept zone visualization); borderline spend (risk 65, pending); approve; run benchmark; verify chain. Kill switch blocks further action; reset explicitly. Spend and email are simulation only; no real payments or email transmission. Action healing is limited to containment and operator-approved reset, not automated repair.
## Tests
```sh
python3 test_engine.py
python3 benchmark.py
python3 test_http.py
```
See benchmark.json and http-measured.json for actual local runs. The fixed fixtures are policy-aligned, not proof of general attack detection. Loopback only; no authentication by design, so do not expose the write API publicly. No AWS deployment performed. If deploying a public demo, isolate per-session simulation state and ensure public users cannot access persistent shared operator controls.
## Development disclosure
The earlier AEGIS Physical AI v0.1 pre-event prototype and Phases 1–7 are preserved in the parent branch. The Immune OS gateway is a separate new implementation using only the Python standard library, created during the ForgeHacks event, with AI assistance. The arm twin is newly written and does not connect to real hardware or the earlier Gazebo integration. No claims of proven real-world safety.

## Phase 8
Run python3 phase8_stress.py /tmp/aegis-phase8.json for a separate 40-case synthetic HTTP evaluation and ten stress/recovery checks. See PHASE8.md, phase8-baseline.json and phase8-measured.json. New suite measured 37/40 correct (26/28 expected blocks, 1/12 false-positive blocks); ten infrastructure checks completed as expected after hardening. This includes characterization of an undetected valid-prefix truncation after restart. No independent third-party certification.

## Phase 9
The default new audit is runtime/phase9/audit.jsonl. Legacy audit files are preserved but not automatically trusted by the new checkpoint code. Use python3 server.py --port 8893 to open a separate demo, and see PHASE9.md for the measured comparison, fresh untuned set, source manifest and remaining trust limits. An authenticated local checkpoint now detects isolated log truncation/rewrite across restart; coordinated rollback and key compromise remain outside its protection. The old phase reports and baseline metrics remain unchanged.

## Startup reliability update
Use python3 server.py (default 8893). If a compatible gateway already responds on that port, the command exits cleanly; open http://127.0.0.1:8893/ directly. New processes take an advisory audit lock. Do not share audit paths with an older running process. See STARTUP_FIX.md and test_startup.py.

## Optional NVIDIA Warp motion cross-check
See NVIDIA_WARP.md and warp-measured.json for the tested CPU implementation and
separate launch instructions. Default gateway has no extra dependencies. Optional
Warp mode blocks motion if its geometry check fails or disagrees with Python.

## NVIDIA suite (optional)
See nvidia_suite/README.md for tested local Nemotron and NeMo advisory reviews,
OpenUSD scene export, the ARM64 CPU container and hardware-dependent preparation.
Model findings do not override the deterministic action gateway.
