from typing import Literal, Optional
from pydantic import BaseModel, Field


SimulationScenario = Literal[
    "normal",
    "overheating",
    "overvoltage",
    "undervoltage",
    "sensor_failure",
    "communication_failure",
    "multiple_abnormal",
]


class SimulationStartRequest(BaseModel):
    scenario: SimulationScenario = "normal"
    speed: float = Field(1.0, ge=0.25, le=10.0)
    transformer_code: str = "TR-001"


class SimulationStatusResponse(BaseModel):
    running: bool
    scenario: SimulationScenario
    speed: float
    tick_count: int
    last_tick_at: Optional[str] = None
    transformer_code: str
    mode: Literal["LIVE HARDWARE", "SIMULATION MODE", "DISCONNECTED"]
