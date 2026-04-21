from fastapi import APIRouter
from app.services.room_service import get_all_rooms

router = APIRouter()


@router.get("/rooms")
async def rooms():
    docs = await get_all_rooms()

    # Convert datetime to ISO for JSON
    out = []
    for d in docs:
        if d.get("last_ts"):
            d["last_ts"] = d["last_ts"].isoformat()
        if d.get("admin_blocked_at"):
            d["admin_blocked_at"] = d["admin_blocked_at"].isoformat()
        out.append(d)

    return out