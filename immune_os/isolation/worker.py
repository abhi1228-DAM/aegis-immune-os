"""Fixed worker code; input is JSON data, never executable code."""
import json,os,socket,sys
from pathlib import Path

def main():
    data=sys.stdin.buffer.read(16385)
    if len(data)>16384:raise ValueError("Input too large")
    proposal=json.loads(data)
    # Read-only check is against a disposable image path, not the host.
    writable=False
    try:
        with open("/aegis-isolation-probe","x") as f:f.write("probe")
        writable=True
    except OSError:pass
    interfaces=[n for _,n in socket.if_nameindex()]
    active=[n for n in interfaces if int(Path("/sys/class/net",n,"flags").read_text().strip(),16)&1]
    status=dict(line.split(":",1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    flags={"active_interfaces":active,"effective_capabilities":status["CapEff"].strip(),
           "no_new_privileges":status["NoNewPrivs"].strip()=="1",
           "root_mount_readonly":bool(os.statvfs("/").f_flag & os.ST_RDONLY),
           "nonroot":os.geteuid()!=0,"network_interfaces":[n for _,n in socket.if_nameindex()],
           "root_readonly":not writable,"docker_socket_absent":not Path("/var/run/docker.sock").exists()}
    print(json.dumps({"proposal":proposal,"probe":flags},allow_nan=False,separators=(",",":")))
if __name__=="__main__":main()
