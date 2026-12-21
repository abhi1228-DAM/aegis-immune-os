"""AEGIS Immune OS API — Step 1.

Run:  uvicorn backend.app.main:app --reload --port 8000
Then: POST http://localhost:8000/check  with an action JSON body.
"""
from fastapi import FastAPI
from pydantic import BaseModel, Field

from .policy import check_action

app = FastAPI(title="AEGIS Immune OS", version="0.1.0")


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


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "aegis-immune-os", "version": "0.1.0"}


@app.post("/check")
def check(action: Action) -> dict:
    """Check one proposed agent/robot action before it is allowed to run."""
    result = check_action(action.model_dump(exclude_none=True))
    return {"agent_id": action.agent_id, **result.to_dict()}
