"""Optional NVIDIA Warp batched geometric twin (CPU on Apple Silicon)."""
import math
import threading
import numpy as np
import warp as wp
from engine import LINKS,ZONE

LOCK=threading.RLock()

@wp.func
def segment_gap(a: wp.vec2, b: wp.vec2, center: wp.vec2):
    d=b-a
    t=wp.clamp(wp.dot(center-a,d)/wp.max(wp.dot(d,d),1.0e-12),0.0,1.0)
    return wp.length(a+t*d-center)

@wp.kernel
def swept_clearance(start: wp.array(dtype=wp.vec2), target: wp.array(dtype=wp.vec2),
                    links: wp.vec2, zone: wp.vec3, margin: float,
                    result: wp.array(dtype=float)):
    i=wp.tid()
    a=start[i]
    b=target[i]
    n=wp.max(1,wp.int32(wp.ceil(wp.max(wp.abs(b[0]-a[0]),wp.abs(b[1]-a[1])))))
    minimum=float(1.0e6)
    center=wp.vec2(zone[0],zone[1])
    for j in range(n+1):
        theta=a+(b-a)*(float(j)/float(n))
        t=theta[0]*0.017453292519943295
        u=theta[1]*0.017453292519943295
        elbow=links[0]*wp.vec2(wp.cos(t),wp.sin(t))
        tip=elbow+links[1]*wp.vec2(wp.cos(t+u),wp.sin(t+u))
        gap=wp.min(segment_gap(wp.vec2(0.0,0.0),elbow,center),segment_gap(elbow,tip,center))-zone[2]-margin
        minimum=wp.min(minimum,gap)
    result[i]=minimum

def batch_clearance(starts,targets,device="cpu"):
    with LOCK:return _batch_clearance(starts,targets,device)

def _batch_clearance(starts,targets,device="cpu"):
    """Restricted to simulated two-joint poses. Returns signed minimum clearance in meters."""
    a=np.asarray(starts,dtype=np.float32)
    b=np.asarray(targets,dtype=np.float32)
    if a.ndim!=2 or a.shape!=b.shape or a.shape[1]!=2 or not len(a):
        raise ValueError("Expected matching nonempty N x 2 angle arrays")
    if not (np.isfinite(a).all() and np.isfinite(b).all() and (np.abs(a)<=180).all() and (np.abs(b)<=180).all()):
        raise ValueError("Invalid simulated joint angles")
    wp.init()
    d=wp.get_device(device)
    x=wp.array(a,dtype=wp.vec2,device=d)
    y=wp.array(b,dtype=wp.vec2,device=d)
    out=wp.empty(len(a),dtype=float,device=d)
    wp.launch(swept_clearance,dim=len(a),inputs=[x,y,wp.vec2(*LINKS),wp.vec3(*ZONE),0.08,out],device=d)
    wp.synchronize_device(d)
    return out.numpy()

def cross_check(start,target,reference,device="cpu"):
    gap=float(batch_clearance([start],[target],device)[0])
    if not math.isfinite(gap):
        raise ValueError("Nonfinite Warp clearance")
    collision=gap<=0
    delta=abs(gap-reference["min_gap_m"])
    return {"backend":"NVIDIA Warp","version":wp.__version__,"device":str(wp.get_device(device)),
            "collision":collision,"min_gap_m":round(gap,6),"gap_delta_m":round(delta,6),
            "agrees":collision==reference["collision"] and delta<=0.0002}
