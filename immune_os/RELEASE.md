# Validated release
This standard-library gateway is a distinct implementation from the older FastAPI stack at repository root. The earlier stack and its commits are retained; do not combine their benchmark numbers. Phase 9 code and reports were imported from local AEGIS Physical AI commit 7841df7; prior local commits 5942b92 (initial Immune OS), 1edab4d (Phase 8), and the earlier AEGIS prototype and Phase 1–7 work are preserved in the local source repository. Imported code was developed with AI assistance.

## Architecture
    Simulated action -> /check -> schema and agent permission
        -> heuristic content boundaries
        -> spend policy OR swept geometric arm twin
        -> allow / human approval / block
        -> simulated state only
        -> SHA-256 audit + authenticated local checkpoint

Human approval re-enters the same gate; kill switch blocks subsequent managed actions. No physical hardware, payment, email or arbitrary agent execution.

Run: cd immune_os && python3 server.py --port 8893. Open localhost:8893.
Public static playback: https://abhi1228-dam.github.io/aegis-immune-os/
The public site uses recorded responses, not a live execution API. It imposes no cloud runtime or payment requirement. For the live system, use the local server. A separate AWS deployment is not performed.

## Reproduce
python3 test_engine.py
python3 test_checkpoint.py
python3 test_http.py
python3 phase8_stress.py /tmp/regression.json
python3 phase9_fresh.py /tmp/fresh.json

To regenerate recorded API evidence: python3 release_demo.py (optional --video needs Pillow, OpenCV and NumPy). The video is an evidence walkthrough, not a live screen recording. The report captures misses rather than hiding them. Read PHASE9.md for all limitations.
