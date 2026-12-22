# NVIDIA Warp: redundant simulated digital-twin check

NVIDIA Warp 1.20.1 is installed in a **separate** Mac virtual environment at
~/ml-environments/aegis-warp. NVIDIA documents Apple Silicon wheels as CPU-only
(https://nvidia.github.io/warp/latest/user_guide/installation.html).
No CUDA, Metal acceleration, Omniverse/Isaac Sim, NVIDIA GPU or physical robot is used.

## Why
The deterministic Python twin remains authoritative. Warp independently implements
the same two-link geometry and sampled swept-clearance calculation using a compiled
kernel. Opt-in gateway mode cross-checks each valid motion that reaches geometry
evaluation. Disagreement in collision flag or clearance tolerance, or backend
unavailability, denies the simulated motion. Audit events include the numeric
Warp cross-check evidence when present. The two implementations share model
assumptions, so parity does not establish real-world safety or diversity of fault modes.

## Run
On this Mac:
    cd ~/aegis-physical-ai/immune_os
    AEGIS_WARP=1 AEGIS_WARP_DEVICE=cpu ~/ml-environments/aegis-warp/bin/python server.py --port 8894 --audit runtime/warp/audit.jsonl

Open http://127.0.0.1:8894/. Separate audit path and port preserve the original
gateway on 8893. The dashboard displays the configured mode and actual check
when a motion reaches the twin. The standard-library server remains usable with
AEGIS_WARP unset. An explicit CUDA device is possible on a compatible NVIDIA
system but was not tested here. This is local simulation only.

## Measured results
Seed 20261222, 1,000 synthetic trajectories, Apple Silicon arm64, Python 3.13.7:
- 1,000/1,000 collision decisions matched the Python reference.
- 658 predicted collisions and 342 clear paths.
- Maximum clearance difference 0.00004995 m; all within 0.0002 m. The reference is rounded to four decimals.
- Warmed median Warp batch time 3.61 ms for 1,000 clearance-only checks; Python reference 392.83 ms including trajectory construction. Different work, not a like-for-like speedup.
- Four optional integration tests passed. In isolated HTTP testing the unsafe demo blocked at risk 97, a safe motion allowed at risk 18, both matched Warp, audit verified, 50/50 original fixed fixtures matched with Warp enabled.
- Original eight engine, ten checkpoint and three startup tests passed with default configuration.

Rerun with python -m pip install -r requirements-warp.txt in a separate Python
environment, then python test_warp.py and python warp_benchmark.py --output /tmp/warp-measured.json.
Keep the historical Phase 8/9 reports unchanged. The public playback/video predates
this optional extension and must not be represented as showing Warp execution.
