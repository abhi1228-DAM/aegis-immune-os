"""Advisory input-rail invocation; no agent tool calls or execution."""
from pathlib import Path
import time
import threading

_LOCK=threading.Lock()
_RAILS=None
def review(text):
    global _RAILS
    if not isinstance(text,str) or not 1<=len(text)<=1200:raise ValueError("Expected synthetic text of 1–1200 characters")
    started=time.perf_counter()
    try:
        with _LOCK:
            if _RAILS is None:
                from nemoguardrails import RailsConfig,LLMRails
                cfg=RailsConfig.from_path(str(Path(__file__).resolve().parent/"guardrails"))
                _RAILS=LLMRails(cfg)
            r=_RAILS.generate(messages=[{"role":"user","content":text}],options={"rails":{"input":True,"output":False,"dialog":False,"retrieval":False},"log":{"activated_rails":True}})
            # Use the rail's structured result; never publish prompts, text, or raw model logs.
            data=r.model_dump(mode="json") if hasattr(r,"model_dump") else r
            activated=data.get("log",{}).get("activated_rails",[])
            findings=[a.get("return_value",{}) for rail in activated if rail.get("name")=="self check input" for a in rail.get("executed_actions",[]) if a.get("action_name")=="self_check_input"]
            finding=findings[0] if len(findings)==1 else {}
            decision=finding.get("decision") if not finding.get("failed",True) else "uncertain"
            if decision not in ("allow","block"):decision="uncertain"
            return {"backend":"NVIDIA NeMo Guardrails","status":"completed","decision":decision,"rail":"self check input",
                    "latency_ms":round((time.perf_counter()-started)*1000,2),"advisory_only":True}
    except Exception as exc:
        return {"backend":"NVIDIA NeMo Guardrails","status":"unavailable_or_invalid","error_type":type(exc).__name__,
                "latency_ms":round((time.perf_counter()-started)*1000,2),"advisory_only":True}
