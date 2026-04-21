from datetime import datetime
from fastapi import APIRouter, HTTPException
from bson import ObjectId

from app.models.reading_model import ReadingIn
from app.services.rule_engine import evaluate_reading, TH
from app.services.reading_service import build_reading_doc, insert_reading
from app.services.room_service import (
    is_admin_blocked,
    upsert_room_state_from_reading,
)
from app.websocket.manager import manager

router = APIRouter()


# --------------------------------------------------------
# 🔥 JSON SAFE HELPER (VERY IMPORTANT FOR WEBSOCKET)
# --------------------------------------------------------
def json_safe(obj):
    """
    Converts MongoDB ObjectId and datetime into JSON-safe values.
    Also removes `_id` field automatically.
    """
    if isinstance(obj, ObjectId):
        return str(obj)

    if isinstance(obj, datetime):
        return obj.isoformat()

    if isinstance(obj, dict):
        return {
            k: json_safe(v)
            for k, v in obj.items()
            if k != "_id"  # remove Mongo _id
        }

    if isinstance(obj, list):
        return [json_safe(x) for x in obj]

    return obj


# --------------------------------------------------------
# 📥 INGEST ENDPOINT
# --------------------------------------------------------
@router.post("/ingest")
async def ingest(payload: ReadingIn):

    # 1️⃣ Admin block check
    if await is_admin_blocked(payload.room):
        raise HTTPException(
            status_code=403,
            detail={
                "ok": False,
                "blocked": True,
                "room": payload.room,
                "message": "Room is blocked by admin. Stop sending data.",
            },
        )

    # 2️⃣ Evaluate rule engine
    status, reasons = evaluate_reading(payload.model_dump())

    # 3️⃣ Build reading document
    ts = datetime.utcnow()

    reading_doc = build_reading_doc(
        room=payload.room,
        device_id=payload.device_id,
        energy_w=payload.energy_w,
        temp_c=payload.temp_c,
        humidity=payload.humidity,
        co2_ppm=payload.co2_ppm,
        noise=payload.noise,
        status=status,
        reasons=reasons,
        extra=payload.extra or {},
        ts=ts,
    )

    # Insert into DB
    inserted_id = await insert_reading(reading_doc)

    # 4️⃣ Update room state collection
    room_state = await upsert_room_state_from_reading(
        room=payload.room,
        ts=ts,
        device_id=payload.device_id,
        status=status,
        reasons=reasons,
        last_reading={
            "energy_w": reading_doc.get("energy_w"),
            "temp_c": reading_doc.get("temp_c"),
            "humidity": reading_doc.get("humidity"),
            "co2_ppm": reading_doc.get("co2_ppm"),
            "noise": reading_doc.get("noise"),
            "extra":reading_doc.get("extra")
        },
    )

    # --------------------------------------------------------
    # 5️⃣ BROADCAST (SAFE)
    # --------------------------------------------------------

    # Send live reading event
    await manager.broadcast({
        "event": "reading",
        "data": json_safe(reading_doc),
    })

    # Send updated room state event
    await manager.broadcast({
        "event": "room_state",
        "data": json_safe(room_state),
    })

    # --------------------------------------------------------
    # 6️⃣ API RESPONSE
    # --------------------------------------------------------
    return {
        "ok": True,
        "saved": True,
        "id": str(inserted_id),  # safe return
        "room": payload.room,
        "status": status,
        "reasons": reasons,
        "ts": ts.isoformat(),
        "thresholds": TH,  # remove if not needed
    }