from dotenv import load_dotenv
load_dotenv()
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from starlette.websockets import WebSocketDisconnect
import socketio
from fastapi import FastAPI, Depends
from .auth import get_current_user

from app.core.config import settings
from app.core.database import connect_db, close_db, get_db
from app.websocket.manager import manager

from app.api.ingest import router as ingest_router
from app.api.rooms import router as rooms_router
from app.api.admin import router as admin_router
from app.api.latest import router as latest_router
from app.api.ingest import json_safe

from app.chatbot.chat_router import sio 


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()

    db = get_db()
    await db["readings"].create_index([("ts", -1)])
    await db["readings"].create_index([("room", 1), ("ts", -1)])
    await db["rooms_state"].create_index("room", unique=True)

    yield
    await close_db()


# ✅ Real FastAPI app
fastapi_app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@fastapi_app.get("/health")
async def health():
    return {"ok": True, "name": settings.APP_NAME, "env": settings.APP_ENV}


# ✅ Broadcast WebSocket for dashboard
@fastapi_app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        # ✅ SEND PREVIOUS STATE (snapshot) right after connect
        db = get_db()
        rooms = await db["rooms_state"].find({}, {"_id": 0}).to_list(length=5000)

        await ws.send_json({
            "event": "rooms_snapshot",
            "data": json_safe(rooms),
        })

        # keep alive
        while True:
            await ws.receive_text()

    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws)
# @fastapi_app.get("/me")
# async def me(user=Depends(get_current_user)):
#     return {
#         "supabase_user_id": user.get("sub"),
#         "email": user.get("email"),
#         "meta": user.get("user_metadata", {}),
#     }

# ✅ REST routers
fastapi_app.include_router(ingest_router, tags=["ingest"])
fastapi_app.include_router(rooms_router, tags=["rooms"])
fastapi_app.include_router(admin_router, tags=["admin"])
fastapi_app.include_router(latest_router, tags=["latest"])


# ✅ Mount Socket.IO on SAME SERVER (export this as `app`)
app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)

