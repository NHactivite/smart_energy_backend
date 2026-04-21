from fastapi import APIRouter, Query
from app.services.reading_service import get_latest_readings, get_latest_readings_by_room

router = APIRouter()


@router.get("/latest")
async def latest(
    limit: int = Query(20, ge=1, le=200),
    room: int | None = Query(None, ge=1, le=3),
):
    if room is None:
        docs = await get_latest_readings(limit=limit)
    else:
        docs = await get_latest_readings_by_room(room=room, limit=limit)

    # Convert datetime to ISO
    out = []
    for d in docs:
        if d.get("ts"):
            d["ts"] = d["ts"].isoformat()
        out.append(d)

    return out