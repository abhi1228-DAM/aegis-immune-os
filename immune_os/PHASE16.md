# Phase 16 — authenticated agent identities and approval lifecycle

The new instance uses a separate audit path and optional authentication:
```sh
cd ~/aegis-physical-ai/immune_os
AEGIS_AUTH=1 AEGIS_ISOLATION=1 AEGIS_WARP=1 AEGIS_WARP_DEVICE=cpu AEGIS_NVIDIA_ADVISORY=1 ~/ml-environments/aegis-nvidia/bin/python server.py --port 8898 --audit runtime/phase16/audit.jsonl
```
In a separate terminal, run `python3 open_phase16.py` from this directory. This opens the local browser with the operator token in the fragment (not sent to the HTTP server); the page stores it in the tab's session storage and removes the fragment. No credential is printed or committed. Separate random bearer credentials are stored on disk with mode 0600. The unauthenticated page and minimal health route expose no operator state.

## Roles

The operator credential permits the dashboard, normal simulation checks, isolated worker selection, benchmark, approvals, halt and resume. Each agent credential permits only POST /agent/check with an action and payload. The host derives role from the credential and sends the proposal to the isolated worker; role overrides, operator actions and other agent roles are rejected. Global halt denies subsequent actions and revokes pending approvals; normal policy is rechecked after container completion. Audit records include known request agent and isolated proof where available, not tokens.

## Approval corrections

Five-minute monotonic deadline, limit of 32 pending requests, queue countdown and immediate re-fetch after a pending decision, stable queue controls during polling, distinct blocked / pending / executed explanations. Accept/reject remains single-use and atomic under the engine lock. Budget and global safety policy are checked again at approval. Expired requests cannot execute. Pending approvals are intentionally ephemeral on restart, and expired entries are omitted from snapshots; they are pruned before the next enqueue. The local audit is not a durable approval queue. If integrity fails, pending requests are cleared and the gateway halts.

## Measured verification

33 automated test methods passed on the Mac with actual Docker enabled, including expiry, queue capacity, concurrent single-use approval, operator/agent access checks, role binding, kill revocation, and prior gateway tests. Seven isolation regression cases matched their expected decisions (mean worker round trip 370.71 ms; separate report phase16-isolation-regression.json). Browser smoke against an isolated authenticated instance verified operator login, allowed ticket, permission mismatch blocked, spend approval, rejection, refreshed budget/queue, workcell controls and 50/50 fixed benchmark. No JS runtime exceptions observed. Prior phase 15 report is preserved.

## Limitations

This is a local, opt-in authenticated instance, not production identity management: no external identity provider, TLS, credential rotation UI, multi-user session management or protection against a process running as the same Mac user. Earlier local instances remain deliberately preserved and are not retroactively authenticated. Do not expose operator endpoints publicly. Operator token delivery via local browser fragment is for this trusted development machine; session storage and local credential files remain sensitive. No actual money, network service, hardware or real-world data is used. The seven isolation cases are synthetic, not independent attack coverage. The new phase is not a claim of universal agent containment.
