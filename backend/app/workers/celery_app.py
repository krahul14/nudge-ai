from datetime import datetime, timezone
from celery import Celery
from pymongo import MongoClient

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "nudge_ai_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.beat_schedule = {
    "check-pending-reminders-every-minute": {
        "task": "app.workers.celery_app.check_pending_reminders",
        "schedule": 60.0,
    },
}
celery_app.conf.timezone = "UTC"


@celery_app.task(name="app.workers.celery_app.check_pending_reminders")
def check_pending_reminders() -> dict:
    client = MongoClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB_NAME]
    now = datetime.now(timezone.utc)

    due_reminders = list(
        db.reminders.find({
            "completed": False,
            "notified": False,
            "scheduled_time": {"$lte": now},
        })
    )

    processed = 0
    for rem in due_reminders:
        # In production, dispatch Email / Push / Telegram notification here
        db.reminders.update_one(
            {"_id": rem["_id"]},
            {"$set": {"notified": True, "notified_at": now}},
        )
        processed += 1

    client.close()
    return {"checked_at": now.isoformat(), "notified_count": processed}
