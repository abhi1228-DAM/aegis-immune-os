# ForgeHacks December 2026 submission draft

Project name: AEGIS Immune OS

Elevator pitch: A simulation-first immune system for autonomous AI: intercept actions, evaluate risk, predict robot-zone collisions, request approval and verify decisions.

## Inspiration
Autonomous agents can propose consequential actions. I wanted a transparent gateway that inspects proposed operations before they reach simulated tools, rather than explaining the result afterward.

## What it does
AEGIS mediates actions inside its simulation-only gateway through POST /check. Deterministic permissions, content checks, budget limits and a two-link geometric digital twin produce allow, approve or block decisions with reasons. A human can approve a pending simulated spend; the gateway rechecks current constraints. A kill switch blocks subsequent managed actions. The SHA-256 audit log and authenticated local checkpoint make isolated history changes detectable, including across restart.

## How I built it
Python standard library, threaded HTTP service, HTML/CSS/JavaScript and Canvas. The scope is explicitly local simulation. The public evidence page replays recorded API results; the source runs the interactive gateway locally. I used AI assistance for implementation, tests, documentation and release preparation.

## Challenges and results
The original fixed suite passes 50/50. A separately authored Phase 8 suite originally scored 37/40; after hardening its regression score is 40/40. A 32-case paired development comparison improved from 21/32 to 32/32. A subsequent fresh set scored 14/16 (7/9 expected blocks); two misses remain. The fresh HTTP mean was 2.76 ms on Apple Silicon, including durable local audit writes. All ten stress/recovery checks and ten checkpoint tests completed as expected. These are synthetic evaluations, not independent security or real-world robotic safety certification.

## What I learned
Policy heuristics do not reliably understand intent; success on development fixtures is not proof of unseen threat detection. Human approvals must be rechecked atomically against current state. Local checkpoints improve tamper detection but cannot independently prove integrity against coordinated rollback or key compromise.

## What's next
Independent threat evaluation, external trusted checkpoints and safety-reviewed hardware integration. No real robot, email, payment, automatic repair, training an LLM, or arbitrary agent execution was implemented in this validated gateway.

## Development disclosure
I previously developed RoboFix Edge 2.0 and a pre-hackathon AEGIS Physical AI prototype. The earlier AEGIS source and its subsequent dynamics, planner and Gazebo work remain separately preserved. The validated Immune OS implementation is a separate simulation-only project created and substantially developed during ForgeHacks, using AI assistance. It is published alongside a preserved earlier FastAPI implementation in the public repository; benchmark numbers above refer only to the validated immune_os subdirectory and are not mixed with the earlier stack.

Built with: Python, JavaScript, HTML5, CSS, Canvas, SHA-256, HMAC, GitHub Pages

Code: https://github.com/abhi1228-DAM/aegis-immune-os/tree/main/immune_os
Try it out: https://abhi1228-dam.github.io/aegis-immune-os/
Video MP4 (upload to supported platform before entering required Devpost video field): https://abhi1228-dam.github.io/aegis-immune-os/demo.mp4

Submission checklist: confirm project name, eligible track, solo team, disclosure, supported video hosting URL, and all additional form questions; review before final submission.
