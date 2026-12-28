import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Tuple
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.schemas import AgentAction, ChatResponse
from app.services.llm_service import cosine_similarity, generate_llm_reply, get_embedding


def _parse_relative_time(text: str) -> datetime:
    now = datetime.now(timezone.utc)
    lower = text.lower()
    base = now + timedelta(days=1) if "tomorrow" in lower else now

    # Parse explicit YYYY-MM-DD
    iso_m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", lower)
    if iso_m:
        base = base.replace(year=int(iso_m.group(1)), month=int(iso_m.group(2)), day=int(iso_m.group(3)))
    else:
        months = {
            "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
            "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
        }
        mon_m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+(\d{1,2})\b", lower)
        day_mon_m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", lower)
        if mon_m:
            base = base.replace(month=months[mon_m.group(1)], day=int(mon_m.group(2)))
        elif day_mon_m:
            base = base.replace(month=months[day_mon_m.group(2)], day=int(day_mon_m.group(1)))

    hour = 9
    minute = 0
    m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", lower)
    if m:
        h = int(m.group(1))
        minute = int(m.group(2) or 0)
        ampm = m.group(3)
        if ampm == "pm" and h != 12:
            h += 12
        elif ampm == "am" and h == 12:
            h = 0
        hour = h

    return base.replace(hour=hour, minute=minute, second=0, microsecond=0)


def classify_intent(message: str) -> str:
    lower = message.lower().strip()

    if any(k in lower for k in ["plan my day", "daily plan", "create my schedule", "my fitness schedule"]):
        return "plan_day"
    if any(k in lower for k in ["remind me", "set a reminder", "reminder to"]):
        return "create_reminder"
    if any(k in lower for k in ["my reminders", "list reminders", "pending reminders"]):
        return "list_reminders"
    if any(k in lower for k in ["schedule a meeting", "schedule meeting", "book a meeting", "add event", "calendar event"]):
        return "create_event"
    if any(k in lower for k in ["what do i have planned", "today's schedule", "my calendar", "upcoming events"]):
        return "list_events"
    if any(k in lower for k in ["i prefer", "i like", "remember that i", "i am preparing for"]):
        return "save_memory"
    if any(k in lower for k in ["save note", "save this", "remember this note", "bookmark"]):
        return "save_knowledge"
    if any(k in lower for k in ["what did i save", "search my notes", "find in my notes", "what do i know about"]):
        return "search_knowledge"
    if any(k in lower for k in ["add a task", "create a task", "add task", "new task", "todo:"]):
        return "create_task"
    if any(k in lower for k in ["complete task", "mark task", "finish task", "done with"]):
        return "complete_task"
    if any(k in lower for k in ["my tasks", "list tasks", "show tasks", "pending tasks"]):
        return "list_tasks"
    return "general_chat"


async def handle_chat_message(
    db: AsyncIOMotorDatabase,
    user: dict,
    message: str,
    session_id: str | None = None,
) -> ChatResponse:
    user_id = str(user["_id"])
    now = datetime.now(timezone.utc)
    active_session_id = session_id or str(uuid.uuid4())

    # Save user message to short-term conversation history
    await db.conversations.insert_one({
        "user_id": user_id,
        "session_id": active_session_id,
        "role": "user",
        "message": message,
        "timestamp": now,
    })

    intent = classify_intent(message)
    actions: List[AgentAction] = []
    agent_name = "GeneralAgent"
    reply = ""

    if intent == "create_task":
        agent_name = "TaskAgent"
        title = re.sub(
            r"^(add a task to|create a task to|add task|create task|new task|todo:)\s*",
            "",
            message,
            flags=re.IGNORECASE,
        ).strip() or message
        priority = "high" if "urgent" in message.lower() or "high" in message.lower() else "medium"
        has_date_or_time = bool(
            re.search(r"(tomorrow|today|\d{4}-\d{1,2}-\d{1,2}|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b|\d{1,2}\s*(am|pm))", message.lower())
        )
        due_date = _parse_relative_time(message) if has_date_or_time else None
        doc = {
            "user_id": user_id,
            "title": title,
            "description": "",
            "priority": priority,
            "status": "todo",
            "due_date": due_date,
            "created_at": now,
        }
        res = await db.tasks.insert_one(doc)
        doc["id"] = str(res.inserted_id)
        doc.pop("_id", None)
        if due_date:
            await db.reminders.insert_one({
                "user_id": user_id,
                "message": f"Upcoming task: {title}",
                "scheduled_time": due_date - timedelta(minutes=30),
                "completed": False,
                "notified": False,
                "channel": "push" if user.get("is_guest") else "email",
                "created_at": now,
            })
        actions.append(AgentAction(agent=agent_name, intent=intent, data=doc))
        due_str = due_date.strftime("%b %d, %Y") if due_date else "No due date"
        reply = f"Created Task:\n- **Title:** {title}\n- **Priority:** {priority.title()}\n- **Due Date:** {due_str}"

    elif intent == "list_tasks":
        agent_name = "TaskAgent"
        cursor = db.tasks.find({"user_id": user_id, "status": {"$ne": "completed"}}).sort("created_at", -1).limit(10)
        tasks = await cursor.to_list(length=10)
        if not tasks:
            reply = "You have no pending tasks right now."
        else:
            lines = [f"- [{t['priority'].upper()}] {t['title']} ({t['status']})" for t in tasks]
            reply = "Here are your pending tasks:\n" + "\n".join(lines)
        actions.append(AgentAction(agent=agent_name, intent=intent, data={"count": len(tasks)}))

    elif intent == "complete_task":
        agent_name = "TaskAgent"
        keyword = re.sub(r"^(complete task|mark task|finish task|done with)\s*", "", message, flags=re.IGNORECASE).strip()
        task = await db.tasks.find_one({"user_id": user_id, "title": {"$regex": re.escape(keyword), "$options": "i"}, "status": {"$ne": "completed"}})
        if task:
            await db.tasks.update_one({"_id": task["_id"]}, {"$set": {"status": "completed"}})
            reply = f"Marked task **{task['title']}** as completed."
            actions.append(AgentAction(agent=agent_name, intent=intent, data={"task_id": str(task["_id"])}))
        else:
            reply = f"I couldn't find an active task matching '{keyword}'."

    elif intent == "create_reminder":
        agent_name = "ReminderAgent"
        scheduled_time = _parse_relative_time(message)
        clean_msg = re.sub(r"^(remind me( tomorrow| today)?( at \d{1,2}(:\d{2})?\s*(am|pm))?\s*(to)?\s*)", "", message, flags=re.IGNORECASE).strip() or message
        doc = {
            "user_id": user_id,
            "message": clean_msg,
            "scheduled_time": scheduled_time,
            "completed": False,
            "notified": False,
            "channel": "push",
            "created_at": now,
        }
        res = await db.reminders.insert_one(doc)
        doc["id"] = str(res.inserted_id)
        doc.pop("_id", None)
        actions.append(AgentAction(agent=agent_name, intent=intent, data=doc))
        reply = f"Reminder set:\n- **Message:** {clean_msg}\n- **Time:** {scheduled_time.strftime('%b %d, %Y at %I:%M %p UTC')}"

    elif intent == "list_reminders":
        agent_name = "ReminderAgent"
        reminders = await db.reminders.find({"user_id": user_id, "completed": False}).sort("scheduled_time", 1).to_list(length=10)
        if not reminders:
            reply = "You have no upcoming reminders."
        else:
            lines = [f"- {r['message']} ({r['scheduled_time'].strftime('%b %d %I:%M %p')})" for r in reminders]
            reply = "Upcoming reminders:\n" + "\n".join(lines)
        actions.append(AgentAction(agent=agent_name, intent=intent, data={"count": len(reminders)}))

    elif intent == "create_event":
        agent_name = "CalendarAgent"
        start_time = _parse_relative_time(message)
        end_time = start_time + timedelta(hours=1)
        title = re.sub(r"^(schedule a meeting|schedule meeting|book a meeting|add event|calendar event)\s*", "", message, flags=re.IGNORECASE).strip() or "Meeting"
        doc = {
            "user_id": user_id,
            "title": title,
            "description": "",
            "start_time": start_time,
            "end_time": end_time,
            "location": "",
            "created_at": now,
        }
        res = await db.calendar_events.insert_one(doc)
        doc["id"] = str(res.inserted_id)
        doc.pop("_id", None)
        actions.append(AgentAction(agent=agent_name, intent=intent, data=doc))
        reply = f"Calendar event scheduled:\n- **Event:** {title}\n- **Start:** {start_time.strftime('%b %d, %Y %I:%M %p UTC')}"

    elif intent == "list_events":
        agent_name = "CalendarAgent"
        events = await db.calendar_events.find({"user_id": user_id}).sort("start_time", 1).to_list(length=10)
        if not events:
            reply = "Your calendar is clear."
        else:
            lines = [f"- {e['start_time'].strftime('%I:%M %p')} - {e['title']}" for e in events]
            reply = "Today's Schedule:\n" + "\n".join(lines)
        actions.append(AgentAction(agent=agent_name, intent=intent, data={"count": len(events)}))

    elif intent == "save_memory":
        agent_name = "MemoryAgent"
        doc = {
            "user_id": user_id,
            "information": message.strip(),
            "category": "preference",
            "created_at": now,
        }
        res = await db.memories.insert_one(doc)
        doc["id"] = str(res.inserted_id)
        doc.pop("_id", None)
        actions.append(AgentAction(agent=agent_name, intent=intent, data=doc))
        reply = f"Got it! I'll remember that: \"{message.strip()}\""

    elif intent == "save_knowledge":
        agent_name = "SearchAgent"
        content = re.sub(r"^(save note|save this|remember this note|bookmark)\s*:?\s*", "", message, flags=re.IGNORECASE).strip() or message
        embedding = await get_embedding(content)
        doc = {
            "user_id": user_id,
            "title": content[:60],
            "content": content,
            "tags": [],
            "source_url": None,
            "embedding": embedding,
            "created_at": now,
        }
        res = await db.knowledge_items.insert_one(doc)
        actions.append(AgentAction(agent=agent_name, intent=intent, data={"id": str(res.inserted_id), "title": doc["title"]}))
        reply = f"Saved to your Personal Knowledge Base:\n\"{content}\""

    elif intent == "search_knowledge":
        agent_name = "SearchAgent"
        query_emb = await get_embedding(message)
        items = await db.knowledge_items.find({"user_id": user_id}).to_list(length=100)
        scored: List[Tuple[float, dict]] = []
        for item in items:
            score = cosine_similarity(query_emb, item.get("embedding", []))
            scored.append((score, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [it for sc, it in scored[:3] if sc > 0.05]
        if not top:
            reply = "I couldn't find any matching notes in your knowledge base."
        else:
            lines = [f"- **{it['title']}**: {it['content']}" for it in top]
            reply = "Here is what you saved:\n" + "\n".join(lines)
        actions.append(AgentAction(agent=agent_name, intent=intent, data={"matches": len(top)}))

    elif intent == "plan_day":
        agent_name = "PlannerAgent"
        memories = await db.memories.find({"user_id": user_id}).to_list(length=10)
        tasks = await db.tasks.find({"user_id": user_id, "status": {"$ne": "completed"}}).limit(5).to_list(length=5)
        events = await db.calendar_events.find({"user_id": user_id}).limit(5).to_list(length=5)

        pref_text = "; ".join(m["information"] for m in memories) if memories else "No specific preferences"
        morning_workout = any("morning" in m["information"].lower() and "workout" in m["information"].lower() for m in memories)

        plan_lines = []
        if morning_workout:
            plan_lines.append("7:00 AM - Morning Workout (based on your preference)")
        else:
            plan_lines.append("8:00 AM - Morning Routine & Planning")

        for e in events:
            plan_lines.append(f"{e['start_time'].strftime('%I:%M %p')} - {e['title']} (Calendar)")
        for idx, t in enumerate(tasks, start=1):
            plan_lines.append(f"{9 + idx}:00 AM - {t['title']} (Task - {t['priority']})")

        if not tasks and not events:
            plan_lines.append("10:00 AM - Deep Work Block")
            plan_lines.append("3:00 PM - Review & Learning")
            plan_lines.append("8:00 PM - Wind Down & Reading")

        reply = "Here is your personalized Daily Plan:\n" + "\n".join(f"- {l}" for l in plan_lines)
        actions.append(AgentAction(agent=agent_name, intent=intent, data={"preferences_used": pref_text}))

    else:
        # General chat with LLM if configured, otherwise helpful fallback
        history = await db.conversations.find({"user_id": user_id, "session_id": active_session_id}).sort("timestamp", -1).limit(6).to_list(length=6)
        history.reverse()
        llm_reply = await generate_llm_reply(
            "You are Nudge AI, a helpful, concise, proactive personal AI assistant that nudges users with tasks, reminders, and daily actions.",
            message,
            history=history,
        )
        reply = llm_reply or (
            "I'm Nudge AI! I can help you manage tasks, set reminders, schedule calendar events, "
            "remember your preferences, search your notes, and plan your day. "
            "Try saying: \"Add a task to complete FastAPI course tomorrow\" or \"Plan my day\"."
        )

    await db.conversations.insert_one({
        "user_id": user_id,
        "session_id": active_session_id,
        "role": "assistant",
        "message": reply,
        "intent": intent,
        "agent": agent_name,
        "timestamp": datetime.now(timezone.utc),
    })

    return ChatResponse(
        reply=reply,
        intent=intent,
        agent=agent_name,
        session_id=active_session_id,
        actions=actions,
        timestamp=datetime.now(timezone.utc),
    )
