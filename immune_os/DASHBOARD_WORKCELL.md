# Workcell console

The dashboard adds an orthographic isometric visualization and overhead metric plan of the actual two-link simulator. Joint positions, TCP coordinates and protected-zone dimensions come from the gateway response; stylized metallic housings and vertical zone extrusion are illustrative, not 3D collision geometry. The sampled pose slider previews the last returned predicted path; it does not command motion. Last decision on page reload is explicitly marked as an audit record, not an inferred execution.

The main gateway's existing halt state, audit log and settings are preserved. Browser rendering checked at 1440×1000 and 390×844. A Chromium smoke passed against a separate temporary audit: live state, view toggles, blocked robot action, sampled path slider and 50/50 fixed benchmark. No runtime exceptions observed. 22 Python gateway/checkpoint/startup/HTTP/console tests passed. No server or simulation physics modified.

Optional browser smoke test (Node 24 and installed Chromium headless shell; set AEGIS_CHROME to its executable if using another path):
```sh
python3 - <<'PY'
import tempfile, subprocess
from pathlib import Path
from phase8_stress import server
with tempfile.TemporaryDirectory() as d:
    with server(Path(d)/"audit.jsonl") as port:
        subprocess.run(["node","test_dashboard_browser.mjs",f"http://127.0.0.1:{port}/"],check=True,timeout=45)
PY
```
Do not run browser smoke against an operational or shared audit.
