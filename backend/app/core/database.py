from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import get_settings

settings = get_settings()


class MongoDB:
    client: AsyncIOMotorClient | None = None
    db: AsyncIOMotorDatabase | None = None


mongodb = MongoDB()


async def connect_to_mongo() -> None:
    mongodb.client = AsyncIOMotorClient(settings.MONGODB_URL)
    mongodb.db = mongodb.client[settings.MONGODB_DB_NAME]
    await ensure_indexes(mongodb.db)


async def close_mongo_connection() -> None:
    if mongodb.client is not None:
        mongodb.client.close()
        mongodb.client = None
        mongodb.db = None


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.users.create_index("email", unique=True)
    await db.tasks.create_index([("user_id", 1), ("status", 1), ("due_date", 1)])
    await db.reminders.create_index([("user_id", 1), ("completed", 1), ("scheduled_time", 1)])
    await db.calendar_events.create_index([("user_id", 1), ("start_time", 1)])
    await db.memories.create_index([("user_id", 1), ("category", 1)])
    await db.knowledge_items.create_index([("user_id", 1), ("created_at", -1)])
    await db.conversations.create_index([("user_id", 1), ("timestamp", -1)])


def get_database() -> AsyncIOMotorDatabase:
    if mongodb.db is None:
        raise RuntimeError("Database is not initialized. Call connect_to_mongo() first.")
    return mongodb.db
