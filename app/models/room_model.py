from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class LastReading(BaseModel):
    energy_w: float
    temp_c: Optional[float] = None
    humidity: Optional[float] = None
    co2_ppm: Optional[int] = None
    noise: Optional[float] = None


class RoomState(BaseModel):
    room: int
    last_ts: Optional[datetime] = None
    last_device_id: Optional[str] = None

    status: Optional[str] = "NORMAL"   # NORMAL / ALERT / BLOCKED
    reasons: Optional[List[str]] = []

    admin_blocked: bool = False        # Manual admin block

    last_reading: Optional[LastReading] = None