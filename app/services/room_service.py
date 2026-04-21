from typing import Any, Dict, List, Optional
from datetime import datetime

from app.core.database import get_db


ROOMS_COL = "rooms_state"


async def get_all_rooms() -> List[Dict[str, Any]]:
    db = get_db()
    docs = await db[ROOMS_COL].find({}, {"_id": 0}).sort("room", 1).to_list(length=100)
    return docs


async def get_room(room: int) -> Optional[Dict[str, Any]]:
    db = get_db()
    doc = await db[ROOMS_COL].find_one({"room": room}, {"_id": 0})
    return doc


async def is_admin_blocked(room: int) -> bool:
    """
    Used by /ingest to reject data if room is blocked.
    """
    db = get_db()
    doc = await db[ROOMS_COL].find_one({"room": room}, {"_id": 0, "admin_blocked": 1})
    return bool(doc and doc.get("admin_blocked") is True)


async def upsert_room_state_from_reading(
    *,
    room: int,
    ts: datetime,
    device_id: str,
    status: str,
    reasons: List[str],
    last_reading: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Update rooms_state with the latest reading summary.
    Keeps admin_blocked/admin_blocked_at if already set.
    """
    db = get_db()

    existing = await db[ROOMS_COL].find_one({"room": room}, {"_id": 0})

    admin_blocked = bool(existing.get("admin_blocked")) if existing else False
    admin_blocked_at = existing.get("admin_blocked_at") if existing else None

    # If room is admin blocked, you may want to keep status "BLOCKED"
    # even if the reading says NORMAL/ALERT.
    effective_status = "BLOCKED" if admin_blocked else status
    effective_reasons = ["admin_block"] if admin_blocked else reasons

    doc = {
        "room": room,
        "last_ts": ts,
        "last_device_id": device_id,
        "admin_blocked": admin_blocked,
        "admin_blocked_at": admin_blocked_at,
        "status": effective_status,
        "reasons": effective_reasons,
        "last_reading": last_reading,
    }

    await db[ROOMS_COL].update_one({"room": room}, {"$set": doc}, upsert=True)
    return doc


async def admin_block_room(room: int) -> Dict[str, Any]:
    """
    Admin forces block. Room becomes BLOCKED in rooms_state.
    """
    db = get_db()
    ts = datetime.utcnow()

    update_data = {
        "admin_blocked": True,
        "admin_blocked_at": ts,
        "status": "BLOCKED",
        "reasons": ["admin_block"],
    }

    # Update only these fields (do not overwrite entire doc)
    await db[ROOMS_COL].update_one(
        {"room": room},
        {"$set": update_data},
        upsert=True,
    )

    # Get updated document
    updated = await db[ROOMS_COL].find_one({"room": room}, {"_id": 0})

    return updated

# async def admin_block_room(room: int) -> Dict[str, Any]:
#     """
#     Admin forces block. Room becomes BLOCKED in rooms_state.
#     """
#     db = get_db()
#     ts = datetime.utcnow()

#     existing = await db[ROOMS_COL].find_one({"room": room}, {"_id": 0}) or {}

#     doc = {
#         **existing,
#         "room": room,
#         "admin_blocked": True,
#         "admin_blocked_at": ts,
#         "status": "BLOCKED",
#         "reasons": ["admin_block"],
#     }

#     await db[ROOMS_COL].update_one({"room": room}, {"$set": doc}, upsert=True)
#     doc.pop("_id", None)
#     return doc


async def admin_unblock_room(room: int) -> Dict[str, Any]:
    """
    Admin removes block. Status goes back to last known state if possible.
    """
    db = get_db()

    existing = await db[ROOMS_COL].find_one({"room": room}, {"_id": 0}) or {}

    # If previously blocked, restore to NORMAL if we don't know last status
    restored_status = existing.get("status")
    if restored_status == "BLOCKED":
        restored_status = "NORMAL"

    doc = {
        **existing,
        "room": room,
        "admin_blocked": False,
        "status": restored_status or "NORMAL",
        "reasons": ["admin_unblock"],
    }

    # keep admin_blocked_at for audit, or remove it if you want:
    # doc.pop("admin_blocked_at", None)

    await db[ROOMS_COL].update_one({"room": room}, {"$set": doc}, upsert=True)
    doc.pop("_id", None)
    return doc