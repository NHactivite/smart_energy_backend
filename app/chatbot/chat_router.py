
import socketio
from app.chatbot.llm import stream_process_msg, get_conversation_history, retriveAllThreads

sio = socketio.AsyncServer(cors_allowed_origins="*", async_mode="asgi")


@sio.event
async def connect(sid, environ):
    print("🔌 Chat client connected:", sid)


@sio.event
async def disconnect(sid):
    print("❌ Chat client disconnected:", sid)


@sio.on("human_message")
async def handle_human_message(sid, data):
    user_input = (data or {}).get("message", "")
    threadId = (data or {}).get("threadId", "")

    async for chunk in stream_process_msg(user_input, threadId):
        if chunk["type"] == "tool_start":
            await sio.emit("tool_status", {"tool": chunk["tool"], "threadId": chunk["threadId"]}, to=sid)
        elif chunk["type"] == "ai_message":
            await sio.emit("ai_chunk", {"text": chunk["text"], "threadId": chunk["threadId"]}, to=sid)

    await sio.emit("ai_done", {"threadId": threadId}, to=sid)

@sio.on("message_history")
async def handle_message_history(sid, data):
    threadId = (data or {}).get("threadId", "")
    history = get_conversation_history(threadId)
    await sio.emit("message_history", {"threadId": threadId, "history": history}, to=sid)


@sio.on("OldThreads_history")
async def handle_old_threads(sid):
    threads = retriveAllThreads()
    await sio.emit("threads_history", {"threads": threads}, to=sid)