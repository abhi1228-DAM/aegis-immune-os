# Operator console upgrade

Launch the local simulation with the existing NVIDIA environment:
```sh
cd ~/aegis-physical-ai/immune_os
AEGIS_WARP=1 AEGIS_WARP_DEVICE=cpu AEGIS_NVIDIA_ADVISORY=1 ~/ml-environments/aegis-nvidia/bin/python server.py --port 8896 --audit runtime/console/audit.jsonl
```
Open http://127.0.0.1:8896/. This instance uses a new audit path; older instances and prototype history are preserved.

The console displays the live gateway, approval queue, simulated budget, arm and projected swept path, Warp evidence, semantic reviews, fixed benchmark results and filterable recent audit entries. All actions remain simulated. Benchmarks use isolated in-memory engines; the displayed check latency excludes HTTP and durable audit writes.

Combined advisory is a conservative aggregation, not enforcement. A block opinion wins, two allow opinions are required for allow, otherwise uncertain. Both reviewers use Nemotron-Mini, so they are correlated and not independent. No text or reviewer vote is written into the enforcement audit. On the eight earlier cases and eight fresh synthetic cases the combined reviewer and direct Nemotron both scored 8/8 per set, NeMo 4/8 per set. Combined fresh mean latency 2513.69 ms, four disagreements. See nvidia_suite/combined-measured.json; older measurements have not been replaced. This does not demonstrate improved accuracy over direct Nemotron.

Validation on Apple Silicon: 21 existing gateway/checkpoint/HTTP/startup tests, 7 Warp/advisory/consensus tests, 1 isolated demo workflow test; JavaScript syntax checked with Node. The live server's benchmark returned 50/50, 30/30 attack blocks, 0 false positives, mean 4.410152 ms, p95 0.1455 ms (warmup affects mean). HTTP page and state verified. Browser layout not independently screenshot-tested. No hardware or CUDA validation.
