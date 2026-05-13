"""MongoDB async client using Motor."""
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

_client: AsyncIOMotorClient | None = None


async def connect_db():
    """Initialize MongoDB connection and create indexes."""
    global _client
    _client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = _client[settings.MONGODB_DB_NAME]

    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.documents.create_index("user_id")
    await db.documents.create_index([("user_id", 1), ("created_at", -1)])
    await db.media.create_index("user_id")
    await db.media.create_index([("user_id", 1), ("created_at", -1)])
    await db.chat_sessions.create_index("user_id")
    await db.chat_sessions.create_index([("user_id", 1), ("created_at", -1)])


async def close_db():
    """Close MongoDB connection."""
    global _client
    if _client:
        _client.close()
        _client = None


def get_database():
    """Get the database instance."""
    if _client is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return _client[settings.MONGODB_DB_NAME]
