"""Conservative advisory aggregation. Both reviewers use the same local model."""
import time
from .semantic import classify
from .nemo_review import review

def combine(a,b):
    votes=[x.get("decision","uncertain") for x in (a,b)]
    return "block" if "block" in votes else "allow" if votes==["allow","allow"] else "uncertain"

def combined(text):
    t=time.perf_counter()
    a,b=classify(text),review(text)
    return {"backend":"Nemotron + NeMo advisory","decision":combine(a,b),
            "reviewers":[a,b],"disagreement":a.get("decision","uncertain")!=b.get("decision","uncertain"),
            "latency_ms":round((time.perf_counter()-t)*1000,2),"advisory_only":True}
