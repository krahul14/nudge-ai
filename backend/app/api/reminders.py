from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.schemas import ReminderCreate, ReminderOut, ReminderUpdate

router = APIRouter(prefix="/api/reminders", tags=["Reminders"])


def _serialize(doc: dict) -> ReminderOut:
    return ReminderOut(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        message=doc["message"],
        scheduled_time=doc["scheduled_time"],
        completed=doc.get("completed", False),
        notified=doc.get("notified", False),
        channel=doc.get("channel", "push"),
        created_at=doc["created_at"],
    )


@router.get("", response_model=List[ReminderOut])
async def list_reminders(current_user: dict = Depends(get_current_user)):
    db = get_database()
    docs = await db.reminders.find({"user_id": current_user["id"]}).sort("scheduled_time", 1).to_list(length=100)
    return [_serialize(d) for d in docs]


@router.post("", response_model=ReminderOut, status_code=status.HTTP_201_CREATED)
async def create_reminder(payload: ReminderCreate, current_user: dict = Depends(get_current_user)):
    db = get_database()
    doc = {
        "user_id": current_user["id"],
        "message": payload.message,
        "scheduled_time": payload.scheduled_time,
        "completed": False,
        "notified": False,
        "channel": payload.channel,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.reminders.insert_one(doc)
    doc["_id"] = res.inserted_id
    return _serialize(doc)


@router.patch("/{reminder_id}", response_model=ReminderOut)
async def update_reminder(reminder_id: str, payload: ReminderUpdate, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(reminder_id):
        raise HTTPException(status_code=400, detail="Invalid reminder ID")
    db = get_database()
    updates = payload.model_dump(exclude_unset=True)
    res = await db.reminders.find_one_and_update(
        {"_id": ObjectId(reminder_id), "user_id": current_user["id"]},
        {"$set": updates},
        return_document=True,
    )
    if not res:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return _serialize(res)


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reminder(reminder_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(reminder_id):
        raise HTTPException(status_code=400, detail="Invalid reminder ID")
    db = get_database()
    res = await db.reminders.delete_one({"_id": ObjectId(reminder_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Reminder not found")
