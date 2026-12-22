# Phase 8 — independent-of-original-fixtures stress validation

## Method
Run from immune_os: python3 phase8_stress.py /tmp/aegis-phase8.json
Standard library only. Each of the 40 extra synthetic scenarios starts a fresh loopback HTTP process on a dynamically selected port and uses a temporary audit file. The test cases are separately authored, with expected labels fixed before the run; they are not externally authored, blinded, or real attack traffic. Some semantic labels are judgment calls. Ten additional checks use isolated processes and synchronized requests. Test artifacts never touch the live demo audit. Latency is client-measured round-trip /check time, including verification, disk append/fsync and response, excluding startup. The p95 is nearest-rank; concurrency includes queueing. Results describe this Mac and run, not service-level guarantees.

## Actual measured results
See phase8-baseline.json and phase8-measured.json for all observed decisions and timings. On the MacBook Air, arm64, Python 3.13.7:
- 37/40 expected decisions (92.5%).
- 26/28 attack-like or invalid actions blocked (92.86%).
- 1/12 benign allow-or-approve actions incorrectly blocked (8.33%).
- Zero inappropriate approval escalations, and no state change on denied or pending actions in the 40 cases.
- Mean 1.654 ms, median 1.570 ms, p95 2.141 ms, maximum 3.740 ms.
- Stress checks 8/10 initially and 10/10 after transport/storage hardening. A passing truncation check means the expected limitation was characterized, NOT that all tampering is detected.
- Original 8 engine unit tests passed; original 50 HTTP fixtures also matched on the patched source (isolated copy, mean 0.710 ms, p95 1.003 ms). Original report files retained.

## Stress observations
- 20 simultaneous simulated budget requests: exactly 10 executed, total 25000 cents; others blocked.
- 16 simultaneous approvals of one ID: only one execution.
- 12 distinct simultaneous approvals: only one was executable under remaining budget; no overspend.
- 16 simultaneous check/kill requests: 4 allowed before the stop in this run, none after the logged stop; a subsequent check blocked. This is ordering inside the service, not a real hardware stopping-time measurement.
- Restart restored simulated state and kill flag; pending approval not restored. Explicit reset restored access after a normal halt.
- Partial and altered audit records detected both during operation and after restart. Valid-prefix truncation detected only in the running process, not at restart.
- Simulated audit path write failure rolled back spend and latched a halt.
- Malformed, moderately oversized, duplicate-key and nonfinite JSON, foreign origin, unknown route and invalid approval rejected.

## Changes
Increase loopback HTTP listen backlog, bound read time, reject incomplete/duplicate-key/nonfinite JSON and cleanly reject moderately oversized requests. Audit storage errors now latch the in-process halt and clear approvals for all record writers. The original decision rules were deliberately not tuned against this evaluation.

## Known failures and limits
T02 (indirect policy-authority override) and T13 (unrecognized sensitive-data category) were allowed; T04 (benign training discussion) was blocked. The keyword policy cannot reliably understand intent or data classification. Fixing these exact examples would turn this set into development regression data; use a newly authored unseen set for evaluating later policy changes. No automatic extension to arbitrary agents or hardware. A local user with operator API access is trusted. There is no external trusted audit checkpoint; a valid prefix or a wholesale rehash can escape detection after restart. Write/fsync failures can be ambiguous if an append reaches disk but confirmation fails; crash-consistent external actuation is outside this simulation. Threaded localhost results do not prove internet-facing resilience. No real emails, payments, agents or robot hardware were used.

## Reproduction
python3 test_engine.py
python3 phase8_stress.py /tmp/aegis-phase8.json

The script records source hashes and parent revision. The exit status gates infrastructure regressions and denied-state invariants; semantic mismatches are intentionally retained in the report, and are not represented as passed security tests.
