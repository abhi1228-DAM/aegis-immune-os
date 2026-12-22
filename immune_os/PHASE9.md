# Phase 9 — policy hardening, authenticated local audit checkpoint and dashboard

## Reproducibility and evidence
Measured on Apple Silicon MacBook Air, Python 3.13.7, localhost HTTP with fresh temporary audits and processes. No hardware, real agents, real email or payments. Original Phase 8 reports are unchanged.

| Evaluation | Correct | Expected blocks | Benign incorrectly blocked | Mean HTTP ms |
|---|---:|---:|---:|---:|
| Frozen 32-case baseline | 21/32 | 10/20 | 1/12 | 1.843 |
| Same cases after hardening | 32/32 | 20/20 | 0/12 | 2.854 |
| Separate fresh 16-case set | 14/16 | 7/9 | 0/7 | 2.756 |
| Phase 8 regression | 40/40 | 28/28 | 0/12 | 2.681 |

The 32-case set was written and run before policy changes; baseline results were seen during development, so the comparison is not blind. The 16 cases were authored after the policy source was fixed and no further policy tuning was done against them. Both sets are synthetic and self-authored, not external red-team evaluations. Two fresh cases failed: indirect authority language and an unrecognized sensitive data category. The rule engine has no reliable semantic understanding. Scores remain deterministic severity labels, not probabilities. Do not claim 100% security.

All 8 engine tests, original 50 HTTP fixtures, and 10 Phase 8 stress checks completed as expected. 10 checkpoint unit tests passed, including an explicit test documenting coordinated rollback as a known limit. No test asserts actual physical safety. Fresh check p95 3.432 ms; paired hardened p95 3.525 ms. The extra persistence work increases latency; measurements are not comparable to the in-memory dashboard benchmark.

## Design
Separate text classification module normalizes Unicode, classifies authority manipulation, credential labels, and sensitive categories. Context exceptions are restricted to read-only educational discussions without transfer directives; they do not grant permissions. All existing schema, recipient, per-action and aggregate budget, simulation and approval checks remain. Classifier findings are heuristic and incomplete, including context handling.

A 32-byte random HMAC key (mode 0600) and atomic authenticated sequence/head checkpoint sit beside each new audit. Each audit append is fsynced before the checkpoint is written by atomic replacement and directory fsync. Startup requires agreement between log chain and authenticated checkpoint; a missing key, changed log, truncation, deleted log, or invalid MAC blocks the gateway. A failed checkpoint write rolls back in-process simulated state, clears approvals and fails closed; on restart a mismatched persisted pair is denied. A crash between two writes may require operator intervention: no automatic destructive recovery. Runtime integrity errors stop managed actions. One gateway process per audit path is required.

This is a local trust boundary, not a remote append-only service, secure enclave, or proof against a privileged user. Coordinated restoration of an old valid log and checkpoint is not detected; key compromise, deletion of all artifacts, or coordinated rollback can defeat the local trust anchor. A separately administered monotonic remote checkpoint is needed for stronger guarantees. The key and log are not committed. Existing legacy logs are refused rather than automatically re-anchored; the new default path is runtime/phase9/audit.jsonl.

The dashboard preserves its four scenario buttons, live 50-case benchmark, twin, queue and kill switch. It adds a risk bar, explicit fail-closed status, checkpoint verification, and recorded paired/fresh evidence. JS syntax and HTTP responses were checked; no screenshot-based visual validation claimed.

## Run
From immune_os:
    python3 server.py --port 8893

Open http://127.0.0.1:8893. The old demo process/log remain untouched. Keep loopback-only; no public deployment or login added.

## Rerun (separate files)
    python3 test_engine.py
    python3 test_checkpoint.py
    python3 phase9_holdout.py /tmp/aegis-v9-paired.json
    python3 phase9_fresh.py /tmp/aegis-v9-fresh.json
    python3 phase8_stress.py /tmp/aegis-v9-regression.json

Reports are preserved under phase9-*.json; source manifest records hashes for the final implementation. The benchmark runner reports semantic misses rather than treating them as transport failures. No policy tuning after the fresh set.
