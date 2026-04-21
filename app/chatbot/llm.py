

import os
import uuid
from typing import TypedDict, Annotated, List

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    AIMessage,
    ToolMessage,
    SystemMessage,
)

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver

from app.chatbot.tools import build_tools

load_dotenv()

llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    temperature=0.2,
)

tools = build_tools()
llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)


class ChatState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]


def chat_node(state: ChatState):
    messages = state["messages"]

    sys = SystemMessage(
        content=(
            "You are Smart Energy Assistant.\n"
            "You have LIVE access to room data via tools:\n"
            "- get_rooms_state()\n"
            "- get_room_latest(room, limit)\n\n"
            "RULES:\n"
            "1) If user asks about room(s) / temperature / energy / CO2 / noise / status / alerts / blocked,\n"
            "   you MUST call get_rooms_state() before answering.\n"
            "2) If user mentions a specific room number, also call get_room_latest(room, limit=1).\n"
            "3) Use tool results to answer with real values.\n"
            "4) If tool returns ok:false, say backend/DB issue clearly.\n"
        )
    )

    resp = llm_with_tools.invoke([sys] + messages)

    # Ensure tool call IDs exist
    if hasattr(resp, "tool_calls") and resp.tool_calls:
        for tc in resp.tool_calls:
            if not tc.get("id"):
                tc["id"] = str(uuid.uuid4())

    return {"messages": [resp]}


graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", tool_node)

graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")
graph.add_edge("chat_node", END)

chatbot = graph.compile(checkpointer=MemorySaver())


async def stream_process_msg(user_input: str, threadId: str):
    if not threadId:
        threadId = str(uuid.uuid4())

    config = {"configurable": {"thread_id": threadId}}

    async for chunk, _ in chatbot.astream(
        {"messages": [HumanMessage(content=user_input)]},
        config=config,
        stream_mode="messages",
    ):
        if isinstance(chunk, ToolMessage):
            tool_name = getattr(chunk, "name", "unknown_tool")
            yield {"type": "tool_start", "tool": tool_name, "threadId": threadId}

        elif isinstance(chunk, AIMessage):
            if chunk.content:
                yield {"type": "ai_message", "text": chunk.content, "threadId": threadId}


def get_conversation_history(threadId: str):
    if not threadId:
        return []
    config = {"configurable": {"thread_id": threadId}}
    snapshot = chatbot.get_state(config)
    msgs = snapshot.values.get("messages", [])
    return [{"role": m.type, "content": getattr(m, "content", "")} for m in msgs]


def retriveAllThreads():
    return []