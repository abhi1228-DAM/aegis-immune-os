"""Host broker. Docker is the containment boundary; the worker supplies data only."""
import json,os,shutil,subprocess,threading,time,uuid
from pathlib import Path
from engine import POLICIES

IMAGE="aegis-sim-nvidia:local"
CODE=Path(__file__).with_name("worker.py").read_text()
_SLOT=threading.BoundedSemaphore(1)
def enabled():return os.environ.get("AEGIS_ISOLATION")=="1"
def request_valid(data):
    return (isinstance(data,dict) and set(data)=={"worker","proposal"} and
            isinstance(data["worker"],str) and data["worker"] in POLICIES and
            isinstance(data["proposal"],dict) and set(data["proposal"])=={"action","payload"} and
            isinstance(data["proposal"]["action"],str) and isinstance(data["proposal"]["payload"],dict))
def command(docker,image,name):
    return [docker,"run","--rm","--name",name,"-i","--network","none","--read-only",
            "--user","65532:65532","--cap-drop","ALL","--security-opt","no-new-privileges=true",
            "--pids-limit","32","--memory","128m","--memory-swap","128m","--cpus","0.5",
            "--init","--pull","never","--entrypoint","python",image,"-I","-B","-c",CODE]
def run_worker(proposal):
    docker=shutil.which("docker")
    if not docker:raise RuntimeError("Docker unavailable")
    t=time.perf_counter()
    if not _SLOT.acquire(blocking=False):raise RuntimeError("Worker capacity busy")
    name="aegis-isolated-"+uuid.uuid4().hex[:16]
    started=False
    try:
        i=subprocess.run([docker,"image","inspect",IMAGE,"--format","{{.Id}}"],capture_output=True,text=True,timeout=8,check=True)
        image=i.stdout.strip()
        if not image.startswith("sha256:") or len(image)!=71:raise RuntimeError("Invalid image ID")
        raw=json.dumps(proposal,allow_nan=False,separators=(",",":")).encode()
        if len(raw)>16000:raise ValueError("Proposal too large")
        started=True
        r=subprocess.run(command(docker,image,name),input=raw,capture_output=True,timeout=25,check=True)
        if len(r.stdout)>18000:raise RuntimeError("Unexpected worker output")
        data=json.loads(r.stdout)
        if not isinstance(data,dict) or set(data)!={"proposal","probe"} or data["proposal"]!=proposal:
            raise RuntimeError("Invalid worker response")
        p=data["probe"]
        if not isinstance(p,dict) or p.get("nonroot") is not True or p.get("root_readonly") is not True or p.get("docker_socket_absent") is not True or p.get("active_interfaces")!=["lo"] or p.get("root_mount_readonly") is not True or p.get("effective_capabilities")!="0000000000000000" or p.get("no_new_privileges") is not True:
            raise RuntimeError("Isolation probe failed")
        return {"proposal":data["proposal"],"probe":p,"image_id":image,
                "latency_ms":round((time.perf_counter()-t)*1000,2)}
    finally:
        if started:
            # Remove only this broker-created container if the client timed out.
            try:subprocess.run([docker,"rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
            except (OSError,subprocess.TimeoutExpired):pass
        _SLOT.release()
def submit(engine,data):
    if not request_valid(data):return engine.isolation_reject("Invalid isolated proposal schema")
    if engine.snapshot()["state"]["halted"]:return engine.isolation_reject("Global kill switch is active")
    try:r=run_worker(data["proposal"])
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError):
        return engine.isolation_reject("Isolated worker unavailable or probe failed")
    # Identity comes from the host-selected worker, never from the worker payload.
    evidence={"worker":data["worker"],"probe":r["probe"],"image_id":r["image_id"],"latency_ms":r["latency_ms"]}
    return engine.check({"agent":data["worker"],**r["proposal"]},event="isolated_check",isolation=evidence)
