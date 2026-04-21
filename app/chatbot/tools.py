

from datetime import datetime
from langchain_core.tools import tool

from app.services.room_service import get_all_rooms
from app.services.reading_service import get_latest_readings_by_room


def _iso(x):
    if isinstance(x, datetime):
        return x.isoformat()
    return x


@tool
async def get_rooms_state() -> dict:
    """Fetch latest state for all rooms from DB (same as GET /rooms)."""
    try:
        docs = await get_all_rooms()
        out = []
        for d in docs:
            if d.get("_id"):
                d["_id"] = str(d["_id"])
            if d.get("last_ts"):
                d["last_ts"] = _iso(d["last_ts"])
            if d.get("admin_blocked_at"):
                d["admin_blocked_at"] = _iso(d["admin_blocked_at"])
            out.append(d)
        return {"ok": True, "rooms": out}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool
async def get_room_latest(room: int, limit: int = 1) -> dict:
    """Fetch latest reading for one room from DB (same as GET /latest?room=...&limit=...)."""
    try:
        docs = await get_latest_readings_by_room(room=room, limit=limit)
        out = []
        for d in docs:
            if d.get("_id"):
                d["_id"] = str(d["_id"])
            if d.get("ts"):
                d["ts"] = _iso(d["ts"])
            out.append(d)
        return {"ok": True, "room": room, "data": out}
    except Exception as e:
        return {"ok": False, "room": room, "error": str(e)}


def build_tools():
    return [get_rooms_state, get_room_latest]