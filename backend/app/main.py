"""AEGIS Immune OS API + dashboard.

Run:  uvicorn backend.app.main:app --reload --port 8000
Then open http://localhost:8000/ for the dashboard,
or POST http://localhost:8000/check with an action JSON body.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .benchmark import run_benchmark
from .policy import check_action
from .telemetry import assess_telemetry

app = FastAPI(title="AEGIS Immune OS", version="0.2.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

DASHBOARD = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


class RobotCommand(BaseModel):
    speed_mps: float | None = None
    force_n: float | None = None
    target_zone: str | None = None


class Action(BaseModel):
    agent_id: str = "demo-agent"
    tool: str = Field(..., examples=["email"])
    operation: str = Field(..., examples=["send"])
    target: str = ""
    payload: str = ""
    context: str = ""
    command: str = ""
    domain: str = ""
    amount: float | None = None
    robot: RobotCommand | None = None


@app.get("/")
def dashboard() -> FileResponse:
    """Serve the Step 2 dashboard + robot twin."""
    return FileResponse(DASHBOARD, media_type="text/html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "aegis-immune-os", "version": "0.2.0"}


@app.get("/benchmark")
def benchmark() -> dict:
    """Run the 50-scenario benchmark live and return headline metrics."""
    b = run_benchmark()
    return {k: v for k, v in b.items() if k != "results"}


class TelemetrySample(BaseModel):
    motor_current_a: float
    vibration_mm_s: float
    temperature_c: float
    position_error_deg: float


@app.post("/telemetry")
def telemetry(sample: TelemetrySample) -> dict:
    """Assess robot health telemetry; returns status, score, heal plan."""
    return assess_telemetry(sample.model_dump())


@app.post("/check")
def check(action: Action) -> dict:
    """Check one proposed agent/robot action before it is allowed to run."""
    result = check_action(action.model_dump(exclude_none=True))
    return {"agent_id": action.agent_id, **result.to_dict()}
