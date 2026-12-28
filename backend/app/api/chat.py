import re
from typing import List, Optional
from fastapi import APIRouter, Depends, Query

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.schemas import ChatRequest, ChatResponse, ConversationMessageOut
from app.services.agent_orchestrator import handle_chat_message

router = APIRouter(prefix="/api/chat", tags=["AI Chat"])


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, current_user: dict = Depends(get_current_user)):
    db = get_database()
    return await handle_chat_message(
        db=db,
        user=current_user,
        message=payload.message,
        session_id=payload.session_id,
    )


def _summarize_session_title(raw: str) -> str:
    text = raw.strip()
    lower = text.lower()
    if lower.startswith(("add a task", "create a task", "add task", "new task")):
        topic = re.sub(r"^(add a task to|create a task to|add task|create task|new task)\s*", "", text, flags=re.IGNORECASE).strip()
        return f"Task: {topic[:36]}" if topic else "New Task"
    if lower.startswith(("remind me", "set a reminder")):
        topic = re.sub(r"^(remind me( tomorrow| today)?( at \d{1,2}(:\d{2})?\s*(am|pm))?\s*(to)?\s*|set a reminder to\s*)", "", text, flags=re.IGNORECASE).strip()
        return f"Reminder: {topic[:32]}" if topic else "Reminder"
    if "plan my day" in lower:
        return "Daily Plan & Schedule"
    cleaned = re.sub(
        r"^(what is|what are|who is|explain|tell me about|how does|how to|can you)\s+",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip(" ?.!").strip()
    if not cleaned:
        cleaned = text
    return (cleaned[0].upper() + cleaned[1:])[:42]


@router.get("/sessions")
async def list_sessions(current_user: dict = Depends(get_current_user)):
    db = get_database()
    pipeline = [
        {"$match": {"user_id": current_user["id"], "session_id": {"$exists": True, "$ne": None}}},
        {"$sort": {"timestamp": 1}},
        {
            "$group": {
                "_id": "$session_id",
                "title": {"$first": "$message"},
                "updated_at": {"$last": "$timestamp"},
            }
        },
        {"$sort": {"updated_at": -1}},
        {"$limit": 20},
    ]
    docs = await db.conversations.aggregate(pipeline).to_list(length=20)
    return [
        {"session_id": d["_id"], "title": _summarize_session_title(d["title"]), "updated_at": d["updated_at"]}
        for d in docs
    ]


@router.get("/history", response_model=List[ConversationMessageOut])
async def history(
    session_id: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    db = get_database()
    query = {"user_id": current_user["id"]}
    if session_id:
        query["session_id"] = session_id
    docs = (
        await db.conversations.find(query)
        .sort("timestamp", 1)
        .to_list(length=100)
    )
    return [
        ConversationMessageOut(
            id=str(d["_id"]),
            user_id=d["user_id"],
            role=d["role"],
            message=d["message"],
            intent=d.get("intent"),
            agent=d.get("agent"),
            timestamp=d["timestamp"],
        )
        for d in docs
    ]
