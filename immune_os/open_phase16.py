"""Open the local authenticated dashboard without printing credentials."""
import json,subprocess
from pathlib import Path
p=Path(__file__).resolve().parent/"runtime/phase16/audit.jsonl.auth.key"
operator=json.loads(p.read_text())["operator"]
subprocess.run(["open","http://127.0.0.1:8898/#operator="+operator],check=True)
