"""Capture a narrated-demo storyboard from an isolated authenticated gateway."""
import json,os,subprocess,tempfile
from pathlib import Path
from phase8_stress import server
from identity import key_path
ROOT=Path(__file__).resolve().parent
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("output",type=Path);a=p.parse_args()
    os.environ.update(AEGIS_AUTH="1",AEGIS_ISOLATION="1",AEGIS_WARP="1",AEGIS_WARP_DEVICE="cpu",AEGIS_NVIDIA_ADVISORY="1")
    with tempfile.TemporaryDirectory(prefix="aegis-video-") as d:
        path=Path(d)/"audit.jsonl"
        with server(path) as port:
            token=json.loads(key_path(path).read_text())["operator"]
            subprocess.run(["node",str(ROOT/"capture_phase16_demo.mjs"),f"http://127.0.0.1:{port}/#operator={token}",str(a.output.resolve())],check=True,timeout=160)
