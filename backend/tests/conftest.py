"""Shared test fixtures — mocked DB, Redis, Gemini, and test client."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient, ASGITransport
from datetime import datetime
from bson import ObjectId


# ---------------------------------------------------------------------------
# Fake MongoDB
# ---------------------------------------------------------------------------

def _matches(doc: dict, filter_dict: dict) -> bool:
    for k, v in filter_dict.items():
        if doc.get(k) != v:
            return False
    return True


class FakeCollection:
    def __init__(self):
        self._docs: dict = {}

    async def create_index(self, *args, **kwargs):
        pass

    async def insert_one(self, doc):
        doc_id = doc.get("_id", ObjectId())
        doc["_id"] = doc_id
        self._docs[str(doc_id)] = doc
        return MagicMock(inserted_id=doc_id)

    async def find_one(self, filter_dict, projection=None):
        for doc in self._docs.values():
            if _matches(doc, filter_dict):
                result = doc.copy()
                if projection:
                    for k, v in projection.items():
                        if v == 0 and k in result:
                            del result[k]
                return result
        return None

    def find(self, filter_dict=None, projection=None):
        return FakeCursor(self._docs, filter_dict or {}, projection)

    async def update_one(self, filter_dict, update, **kwargs):
        for doc in self._docs.values():
            if _matches(doc, filter_dict):
                if "$set" in update:
                    doc.update(update["$set"])
                if "$inc" in update:
                    for k, v in update["$inc"].items():
                        doc[k] = doc.get(k, 0) + v
                if "$push" in update:
                    for k, v in update["$push"].items():
                        if isinstance(v, dict) and "$each" in v:
                            doc.setdefault(k, []).extend(v["$each"])
                        else:
                            doc.setdefault(k, []).append(v)
                return MagicMock(modified_count=1)
        return MagicMock(modified_count=0)

    async def delete_one(self, filter_dict):
        for key, doc in list(self._docs.items()):
            if _matches(doc, filter_dict):
                del self._docs[key]
                return MagicMock(deleted_count=1)
        return MagicMock(deleted_count=0)


class FakeCursor:
    def __init__(self, docs, filter_dict, projection):
        self._docs = docs
        self._filter = filter_dict
        self._sort_key = None
        self._sort_dir = 1
        self._iter = None

    def sort(self, key, direction=1):
        self._sort_key = key
        self._sort_dir = direction
        return self

    def __aiter__(self):
        filtered = [d.copy() for d in self._docs.values() if _matches(d, self._filter)]
        if self._sort_key:
            filtered.sort(
                key=lambda d: d.get(self._sort_key, ""),
                reverse=(self._sort_dir == -1),
            )
        self._iter = iter(filtered)
        return self

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration


class FakeDB:
    def __init__(self):
        self.users = FakeCollection()
        self.documents = FakeCollection()
        self.media = FakeCollection()
        self.chat_sessions = FakeCollection()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def fake_db():
    return FakeDB()


@pytest.fixture
def test_user_id():
    return str(ObjectId())


@pytest.fixture
def test_user(test_user_id):
    from app.core.security import hash_password
    return {
        "_id": ObjectId(test_user_id),
        "id": test_user_id,
        "email": "test@example.com",
        "name": "Test User",
        "password_hash": hash_password("password123"),
        "created_at": datetime.utcnow(),
    }


@pytest.fixture
async def async_client(fake_db, test_user, test_user_id):
    """
    Test client with:
    - FakeDB injected everywhere get_database() is called
    - get_current_user overridden to skip JWT validation
    - Redis connect/close mocked
    """
    fake_db.users._docs[test_user_id] = test_user.copy()

    from app.core import dependencies
    from app.main import app

    async def _fake_current_user():
        return test_user

    app.dependency_overrides[dependencies.get_current_user] = _fake_current_user

    # Patch all the places get_database is imported/used
    with patch("app.core.database.get_database", return_value=fake_db), \
         patch("app.api.auth.get_database", return_value=fake_db), \
         patch("app.api.documents.get_database", return_value=fake_db), \
         patch("app.api.media.get_database", return_value=fake_db), \
         patch("app.api.chat.get_database", return_value=fake_db), \
         patch("app.core.dependencies.get_database", return_value=fake_db), \
         patch("app.core.database.connect_db", new_callable=AsyncMock), \
         patch("app.core.database.close_db", new_callable=AsyncMock), \
         patch("app.core.redis.connect_redis", new_callable=AsyncMock), \
         patch("app.core.redis.close_redis", new_callable=AsyncMock):

        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
            headers={"Authorization": "Bearer test-token"},
        ) as client:
            yield client

    app.dependency_overrides.clear()
