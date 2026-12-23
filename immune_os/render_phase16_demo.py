"""Render actual sampled dashboard screenshots with macOS synthetic narration and captions."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path
import imageio_ffmpeg
SCENES=[
("01-intro",7,"AEGIS IMMUNE OS | PREDICT BEFORE ACTING","Authenticated local simulation of autonomous agent safety.",
 "AEGIS Immune OS is a safety gateway for autonomous agents and simulated robots."),
("02-block",8,"01 | INTERCEPT AND BLOCK","Malicious ticket: unsafe transfer blocked before execution.",
 "A malicious ticket tries to divert protected information. The policy engine blocks it before any simulated execution."),
("03-twin",10,"02 | PREDICT UNSAFE MOTION","Risk 97/100. NVIDIA Warp agrees with the simulated collision.",
 "Next, the two-link digital twin predicts an unsafe swept trajectory through the protected zone. NVIDIA Warp cross-checks the result."),
("04-pending",8,"03 | HUMAN APPROVAL","A simulated $75 request pauses; no payment or action occurs.",
 "A borderline seventy-five dollar allocation pauses for human approval, with a five-minute expiry."),
("05-approved",7,"04 | APPROVE ONCE","Operator approves; limits are rechecked and the simulated budget updates.",
 "The operator approves once. The gateway rechecks its limits and updates only the simulated budget."),
("06-isolation",10,"05 | CONTAIN AGENT PROPOSALS","Docker diagnostics: loopback only, read-only root, nonroot, no capabilities.",
 "An isolated ticket agent requests an unauthorized spend. The role policy blocks it. The container is network-disabled and read-only."),
("07-nvidia",13,"06 | NVIDIA SEMANTIC ADVISORY","Nemotron blocks; NeMo allows. Combined review chooses block. Advisory only.",
 "Nemotron flags a restricted-data request while NeMo disagrees. The combined reviewer conservatively selects block. Their shared model cannot override the deterministic enforcement gateway."),
("08-benchmark",11,"07 | MEASURE PERFORMANCE","50/50 fixed synthetic cases; 30/30 expected attack blocks; 0 false positives.",
 "The live benchmark returns fifty out of fifty fixed synthetic cases, with every expected attack blocked. This is not independent security certification."),
("09-audit",8,"08 | VERIFY THE AUDIT","Hash chain and local HMAC checkpoint verified. Coordinated rollback is a limitation.",
 "The audit chain and local checkpoint verify successfully. This provides tamper evidence, within its documented local scope."),
("10-halt",8,"09 | EMERGENCY STOP","New actions blocked after halt. No physical robot, payment or email executed.",
 "Finally, the emergency stop denies subsequent actions. This entire demonstration uses simulation, not real hardware or payments."),
]
def run(cmd):subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
def stamp(seconds):
    ms=round(seconds*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
def main():
    p=argparse.ArgumentParser();p.add_argument("capture",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    out=a.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    ff=imageio_ffmpeg.get_ffmpeg_exe();font="/System/Library/Fonts/Supplemental/Arial.ttf"
    bold="/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    if not Path(bold).exists():bold=font
    durations=[];srt=[];cursor=0
    with tempfile.TemporaryDirectory(prefix="aegis-render-") as d:
        tmp=Path(d);clips=[]
        for idx,(name,base,title,caption,narration) in enumerate(SCENES,1):
            audio=tmp/f"{idx}.aiff";t=tmp/f"{idx}-title.txt";c=tmp/f"{idx}-caption.txt"
            t.write_text(title);c.write_text(caption)
            run(["say","-v","Samantha","-r","182","-o",str(audio),narration])
            probe=subprocess.run([ff,"-hide_banner","-i",str(audio)],capture_output=True,text=True)
            m=re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)",probe.stderr)
            if not m:raise RuntimeError("Narration duration unavailable")
            length=int(m[1])*3600+int(m[2])*60+float(m[3])
            seconds=max(base,round(length+0.6,1));durations.append(seconds)
            path=tmp/f"clip{idx:02}.mp4"
            vf=(f"scale=1728:972,pad=1920:1080:96:0:color=0x10171e,"
                f"drawbox=x=0:y=972:w=iw:h=108:color=0x10171e:t=fill,"
                f"drawbox=x=96:y=980:w=6:h=86:color=0x7edbd1:t=fill,"
                f"drawtext=fontfile='{bold}':textfile='{t}':fontcolor=0x7edbd1:fontsize=30:x=116:y=985,"
                f"drawtext=fontfile='{font}':textfile='{c}':fontcolor=white:fontsize=25:x=116:y=1027")
            run([ff,"-hide_banner","-loglevel","error","-y","-loop","1","-framerate","24","-i",str(a.capture/(name+".png")),
                "-i",str(audio),"-t",str(seconds),"-vf",vf,"-af","apad","-c:v","libx264","-preset","veryfast","-crf","21",
                "-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-ac","2",str(path)])
            clips.append(path)
            srt.append(f"{idx}\n{stamp(cursor)} --> {stamp(cursor+seconds)}\n{narration}\n");cursor+=seconds
            print(name,seconds,flush=True)
        join=tmp/"concat.txt";join.write_text("".join(f"file '{p}'\n" for p in clips))
        run([ff,"-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(join),"-c","copy","-movflags","+faststart",str(out)])
    out.with_suffix(".srt").write_text("\n".join(srt))
    out.with_suffix(".json").write_text(json.dumps({"scene_seconds":durations,"duration_seconds":sum(durations),"narration":"macOS Samantha synthetic speech","capture":"Actual UI snapshots, not continuous live footage"},indent=2)+"\n")
    # Decode both streams to completion; any decode errors fail this verification.
    run([ff,"-hide_banner","-loglevel","error","-xerror","-i",str(out),"-f","null","-"])
    print("Decoded complete video:",out.name,"duration",sum(durations),"seconds; bytes",out.stat().st_size,flush=True)
if __name__=="__main__":main()
