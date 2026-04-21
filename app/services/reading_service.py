from typing import Any, Dict, List, Optional
from datetime import datetime

from app.core.database import get_db

READINGS_COL = "readings"


async def insert_reading(doc: Dict[str, Any]) -> str:
    """
    Insert a reading document into MongoDB.
    Returns inserted_id as string.
    """
    db = get_db()
    res = await db[READINGS_COL].insert_one(doc)
    return str(res.inserted_id)


async def get_latest_readings(limit: int = 20) -> List[Dict[str, Any]]:
    """
    Get latest readings across all rooms.
    """
    db = get_db()
    limit = max(1, min(200, int(limit)))

    docs = (
        await db[READINGS_COL]
        .find({}, {"_id": 0})
        .sort("ts", -1)
        .limit(limit)
        .to_list(length=limit)
    )
    return docs


async def get_latest_readings_by_room(room: int, limit: int = 50) -> List[Dict[str, Any]]:
    """
    Get latest readings for a specific room.
    """
    db = get_db()
    limit = max(1, min(500, int(limit)))

    docs = (
        await db[READINGS_COL]
        .find({"room": room}, {"_id": 0})
        .sort("ts", -1)
        .limit(limit)
        .to_list(length=limit)
    )
    return docs


def build_reading_doc(
    *,
    room: int,
    device_id: str,
    energy_w: float,
    temp_c: Optional[float],
    humidity: Optional[float],
    co2_ppm: Optional[int],
    noise: Optional[float],
    status: str,
    reasons: List[str],
    extra: Optional[Dict[str, Any]] = None,
    ts: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Build a MongoDB-ready document shape for a reading.
    Keeps it consistent across your app.
    """
    now = ts or datetime.utcnow()
    return {
        "ts": now,
        "room": int(room),
        "device_id": str(device_id),
        "energy_w": float(energy_w),
        "temp_c": temp_c,
        "humidity": humidity,
        "co2_ppm": co2_ppm,
        "noise": noise,
        "status": status,
        "reasons": reasons or [],
        "extra": extra or {},
    }


async def delete_readings_older_than(days: int = 30) -> int:
    """
    Optional retention helper: delete readings older than N days.
    Returns deleted count.
    """
    db = get_db()
    days = max(1, int(days))
    cutoff = datetime.utcnow().timestamp() - (days * 24 * 60 * 60)
    cutoff_dt = datetime.utcfromtimestamp(cutoff)

    res = await db[READINGS_COL].delete_many({"ts": {"$lt": cutoff_dt}})
    return int(res.deleted_count)