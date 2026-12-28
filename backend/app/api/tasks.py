from datetime import datetime, timedelta, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.schemas import TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


def _serialize_task(doc: dict) -> TaskOut:
    return TaskOut(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        title=doc["title"],
        description=doc.get("description", ""),
        priority=doc["priority"],
        status=doc["status"],
        due_date=doc.get("due_date"),
        created_at=doc["created_at"],
    )


@router.get("", response_model=List[TaskOut])
async def list_tasks(current_user: dict = Depends(get_current_user)):
    db = get_database()
    docs = await db.tasks.find({"user_id": current_user["id"]}).sort("created_at", -1).to_list(length=100)
    return [_serialize_task(d) for d in docs]


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(payload: TaskCreate, current_user: dict = Depends(get_current_user)):
    db = get_database()
    doc = {
        "user_id": current_user["id"],
        "title": payload.title,
        "description": payload.description or "",
        "priority": payload.priority.value,
        "status": payload.status.value,
        "due_date": payload.due_date,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.tasks.insert_one(doc)
    doc["_id"] = res.inserted_id
    if payload.due_date:
        await db.reminders.insert_one({
            "user_id": current_user["id"],
            "message": f"Upcoming task: {payload.title}",
            "scheduled_time": payload.due_date - timedelta(minutes=30),
            "completed": False,
            "notified": False,
            "channel": "push" if current_user.get("is_guest") else "email",
            "created_at": datetime.now(timezone.utc),
        })
    return _serialize_task(doc)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(task_id: str, payload: TaskUpdate, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task ID")
    db = get_database()
    updates = {k: (v.value if hasattr(v, "value") else v) for k, v in payload.model_dump(exclude_unset=True).items()}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    res = await db.tasks.find_one_and_update(
        {"_id": ObjectId(task_id), "user_id": current_user["id"]},
        {"$set": updates},
        return_document=True,
    )
    if not res:
        raise HTTPException(status_code=404, detail="Task not found")
    return _serialize_task(res)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(task_id):
        raise HTTPException(status_code=400, detail="Invalid task ID")
    db = get_database()
    res = await db.tasks.delete_one({"_id": ObjectId(task_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
