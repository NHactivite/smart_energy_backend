from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class ReadingIn(BaseModel):
    """Incoming payload from ESP32 / simulator."""
    room: int = Field(..., ge=1, le=3)
    device_id: str

    energy_w: float
    temp_c: Optional[float] = None
    humidity: Optional[float] = None
    co2_ppm: Optional[int] = None
    noise: Optional[float] = None

    # keep flexible for simulated/extra sensors like pir, co2_slope, presence_label etc.
    extra: Optional[Dict[str, Any]] = {}


class ReadingDB(BaseModel):
    """Stored document shape (what you save in MongoDB)."""
    ts: datetime
    room: int
    device_id: str

    energy_w: float
    temp_c: Optional[float] = None
    humidity: Optional[float] = None
    co2_ppm: Optional[int] = None
    noise: Optional[float] = None

    status: str = "NORMAL"                 # NORMAL / ALERT / BLOCKED
    reasons: List[str] = []

    extra: Dict[str, Any] = {}