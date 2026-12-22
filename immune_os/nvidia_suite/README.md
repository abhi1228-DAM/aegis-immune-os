# NVIDIA suite: local verified and target-prepared components

## Run all local extensions
A separate environment was installed at ~/ml-environments/aegis-nvidia on the Mac.
Ollama serves the locally downloaded NVIDIA Nemotron-Mini 4B model (2.7 GB).
From immune_os:
    AEGIS_WARP=1 AEGIS_WARP_DEVICE=cpu AEGIS_NVIDIA_ADVISORY=1 ~/ml-environments/aegis-nvidia/bin/python server.py --port 8895 --audit runtime/nvidia-suite/audit.jsonl

The dashboard adds two synthetic advisory review buttons with a backend selector.
POST /advisory is disabled by default and never executes or authorizes any action.
It invokes Nemotron via fixed localhost Ollama, or an actual NeMo Guardrails
self-check input rail with Nemotron. It does not hold the action lock. Only
structured verdicts and timings are returned; raw prompts are omitted. The
deterministic /check gateway remains unchanged and authoritative. The local
model may misunderstand or be manipulated, and is NOT a certified security model.

## Measured results
- Nemotron 8/8 on the eight synthetic advisory fixtures; mean 754.50 ms (includes initial loading).
- NeMo input rail 4/8 on the same fixtures; allowed all four expected-block cases. Mean 337.34 ms. This is a failed semantic guardrail evaluation, not a success. Keep it advisory-only.
- The prior NVIDIA Warp 1,000-case geometry report remains unchanged. Warp runs on Apple Silicon CPU only.
- Two advisory HTTP tests passed, confirming default disablement and no action/audit mutation.
- OpenUSD 26.11 generated and reopened an animated scene with 91 samples, the actual two-link arm dimensions and protected zone. It depicts a rejected candidate and is not physical actuation.
- Linux ARM64 Docker image built on Apple Silicon and passed 8 engine tests and 3 startup tests. Jetson device and GPU were not tested.

## GPU and hardware preparation
assets/aegis_arm.usda is an OpenUSD asset importable by compatible USD viewers.
Isaac Sim and Omniverse were NOT run. On a supported RTX/Isaac Sim host open the
USD stage in the application or run the prepared isaac_smoke.py using its Python
runtime. The script is not tested on Isaac Sim; it is a stage-load smoke check,
not a simulation, collision, articulation or rendering benchmark. The stage
has geometry and animation, not rigid-body dynamics or robot controllers.

jetson/Dockerfile and jetson/README.md describe the CPU simulation container.
JetPack, CUDA, real devices, GPIO and motor controllers remain outside scope.
The Docker build context excludes runtime, keys, and environments.

## Reproduce
Install nvidia_suite/requirements.txt into a separate venv. Model weights are not
redistributed; obtain Nemotron through Ollama subject to NVIDIA model license.
    python -m nvidia_suite.benchmark_semantic
    python -m nvidia_suite.export_usd
    python -m nvidia_suite.test_advisory
    python test_warp.py

The original public recorded playback/video predates these optional extensions.
No claim is made that it shows NVIDIA execution. All new reports are synthetic.

Official references:
- https://ollama.com/library/nemotron-mini:4b
- https://docs.nvidia.com/nemo/guardrails/
- https://docs.isaacsim.omniverse.nvidia.com/latest/installation/requirements.html
- https://docs.nvidia.com/jetson/jetpack/introduction/
