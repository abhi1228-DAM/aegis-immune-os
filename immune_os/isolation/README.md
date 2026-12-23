# Phase 15 — isolated proposal runtime

The optional host-controlled broker starts a disposable Docker worker from the previously built local ARM64 image `aegis-sim-nvidia:local` (resolved to its image ID each run, no pull). Fixed Python code receives JSON on stdin and emits a single proposal and diagnostic probe. It does not execute user code, call tools, access hardware, or send email or payments. The host chooses the worker identity from the existing role registry; the proposal cannot supply an identity, approval flag, or host command. Only the gateway can mutate simulated state, after its normal policy and audit checks.

Container flags: network none, no host mounts, read-only root, UID/GID 65532, all capabilities dropped, no-new-privileges, 32 PID limit, 128 MiB memory, 0.5 CPUs, one concurrent worker, 25-second process timeout. A named, broker-created container is cleaned up on completion or timeout. The fixed worker reports its actual read-only mount, effective capabilities, active interfaces, nonroot status and Docker socket absence; the broker rejects failed probes. The host rechecks the kill switch and policy after worker completion. Successful worker evidence is recorded with the gateway decision in the existing hash chain; no raw proposal is added to the audit.

## Run

```sh
cd ~/aegis-physical-ai/immune_os
AEGIS_ISOLATION=1 AEGIS_WARP=1 AEGIS_WARP_DEVICE=cpu AEGIS_NVIDIA_ADVISORY=1 ~/ml-environments/aegis-nvidia/bin/python server.py --port 8897 --audit runtime/isolation/audit.jsonl
```

Open http://127.0.0.1:8897/ and use the Isolated agent runtime panel. The old gateway and audit are untouched.

## Measured evidence

`AEGIS_TEST_DOCKER=1 python3 -m unittest isolation.test_isolation` — 5 test methods including 7 actual Docker scenarios: 7/7 expected decisions, mean worker round trip 506.12 ms on this Mac. All seven probes reported loopback only active, read-only root, nonroot, zero effective capabilities, no-new-privileges, no Docker socket. The worker also observed inactive Linux tunnel devices, so the test checks active interface flags rather than assuming only one interface exists. Separate tests cover malformed identity, Docker failure, kill during worker, feature disabled and existing audit integration. The 22 existing console/gateway/checkpoint/startup/HTTP tests also passed. Browser smoke passed against a separate temporary gateway (allow ticket, block permission mismatch; previous viewport and benchmark tests passed).

## Boundary and limitations

This is a fixed synthetic proposal sandbox, not a general-purpose untrusted-code execution service, production security boundary, or proof of container escape resistance. The probes are worker-reported diagnostics, not independent hardware attestation. The legacy local operator HTTP routes remain accessible to processes on the Mac; they are not authenticated. Only the contained worker is prevented from directly reaching those routes by its network-disabled configuration. Operator role selection is not user authentication. Docker and the local image are trusted; no host mounts are provided. The Docker daemon itself is outside this threat model. No real robot, payment, email or cloud deployment is performed. Existing NVIDIA Warp and advisory modes are unchanged.
