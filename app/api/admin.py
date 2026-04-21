from fastapi import APIRouter, Path
from app.services.room_service import admin_block_room, admin_unblock_room
from app.websocket.manager import manager

router = APIRouter(prefix="/admin")


@router.post("/block/{room}")
async def block_room(room: int = Path(..., ge=1, le=3)):
    doc = await admin_block_room(room)

    # Broadcast updated room state
    if doc.get("last_ts"):
        doc["last_ts"] = doc["last_ts"].isoformat()
    if doc.get("admin_blocked_at"):
        doc["admin_blocked_at"] = doc["admin_blocked_at"].isoformat()

    await manager.broadcast({"event": "room_state", "data": doc})
    return {"ok": True, "room": room, "admin_blocked": True}


@router.post("/unblock/{room}")
async def unblock_room(room: int = Path(..., ge=1, le=3)):
    doc = await admin_unblock_room(room)

    if doc.get("last_ts"):
        doc["last_ts"] = doc["last_ts"].isoformat()
    if doc.get("admin_blocked_at"):
        doc["admin_blocked_at"] = doc["admin_blocked_at"].isoformat()

    await manager.broadcast({"event": "room_state", "data": doc})
    return {"ok": True, "room": room, "admin_blocked": False}