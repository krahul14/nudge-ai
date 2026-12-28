from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.schemas import CalendarEventCreate, CalendarEventOut

router = APIRouter(prefix="/api/calendar", tags=["Calendar"])


def _serialize(doc: dict) -> CalendarEventOut:
    return CalendarEventOut(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        title=doc["title"],
        description=doc.get("description", ""),
        start_time=doc["start_time"],
        end_time=doc["end_time"],
        location=doc.get("location", ""),
        created_at=doc["created_at"],
    )


@router.get("", response_model=List[CalendarEventOut])
async def list_events(current_user: dict = Depends(get_current_user)):
    db = get_database()
    docs = await db.calendar_events.find({"user_id": current_user["id"]}).sort("start_time", 1).to_list(length=100)
    return [_serialize(d) for d in docs]


@router.post("", response_model=CalendarEventOut, status_code=status.HTTP_201_CREATED)
async def create_event(payload: CalendarEventCreate, current_user: dict = Depends(get_current_user)):
    db = get_database()
    doc = {
        "user_id": current_user["id"],
        "title": payload.title,
        "description": payload.description or "",
        "start_time": payload.start_time,
        "end_time": payload.end_time,
        "location": payload.location or "",
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.calendar_events.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize(doc)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID")
    db = get_database()
    res = await db.calendar_events.delete_one({"_id": ObjectId(event_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Event not found")
