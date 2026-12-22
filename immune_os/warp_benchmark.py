"""Deterministic synthetic geometry parity benchmark; not a safety certification."""
import argparse,json,platform,random,statistics,time
from pathlib import Path
import numpy as np
import warp as wp
from engine import twin
from nvidia_warp_twin import batch_clearance

def main():
    p=argparse.ArgumentParser();p.add_argument("--cases",type=int,default=1000)
    p.add_argument("--seed",type=int,default=20261222);p.add_argument("--device",default="cpu")
    p.add_argument("--output",type=Path,default=Path("warp-measured.json"));args=p.parse_args()
    if args.cases<4:p.error("at least 4 cases")
    rng=random.Random(args.seed)
    starts=[[-90,0],[-90,0],[-90,0],[-90,0]]
    targets=[[0,0],[-90,0],[-120,-20],[90,0]]
    for _ in range(args.cases-4):
        starts.append([rng.randint(-180,180),rng.randint(-180,180)])
        targets.append([rng.randint(-180,180),rng.randint(-180,180)])
    warm=time.perf_counter();batch_clearance(starts[:4],targets[:4],args.device);warm_ms=(time.perf_counter()-warm)*1000
    t=time.perf_counter();ref=[twin(a,b) for a,b in zip(starts,targets)];python_ms=(time.perf_counter()-t)*1000
    runs=[];out=None
    for _ in range(5):
        t=time.perf_counter();out=batch_clearance(starts,targets,args.device);runs.append((time.perf_counter()-t)*1000)
    delta=np.abs(out-np.asarray([r["min_gap_m"] for r in ref]))
    actual=out<=0;expected=np.asarray([r["collision"] for r in ref])
    report={"scope":"Synthetic same-geometry parity test against Python reference; no physical robot, not independent safety validation.",
            "seed":args.seed,"cases":len(ref),"warp_version":wp.__version__,"device":str(wp.get_device(args.device)),
            "machine":platform.machine(),"python":platform.python_version(),"cuda_available":wp.is_cuda_available(),
            "reference_collision_cases":int(expected.sum()),"reference_clear_cases":int((~expected).sum()),
            "agreement":int((actual==expected).sum()),"mismatches":np.flatnonzero(actual!=expected).tolist(),
            "max_gap_delta_m":float(delta.max()),"mean_gap_delta_m":float(delta.mean()),
            "clearance_tolerance_m":0.0002,"within_tolerance":int((delta<=.0002).sum()),
            "python_reference_ms":python_ms,"warp_warmup_ms":warm_ms,"warp_batch_ms":runs,
            "warp_median_batch_ms":statistics.median(runs),
            "timing_note":"Python reference constructs sampled paths; Warp returns clearance only. Not a like-for-like speedup measurement."}
    args.output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    if report["agreement"]!=len(ref) or report["within_tolerance"]!=len(ref):raise SystemExit(1)
if __name__=="__main__":main()
