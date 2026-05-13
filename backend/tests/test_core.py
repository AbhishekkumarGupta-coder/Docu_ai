"""Tests for core modules — security, config, file/text utils."""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    decode_access_token, decode_refresh_token,
)


class TestPasswordHashing:
    def test_hash_and_verify(self):
        hashed = hash_password("testpassword123")
        assert verify_password("testpassword123", hashed) is True
        assert verify_password("wrongpassword", hashed) is False

    def test_different_hashes(self):
        h1 = hash_password("password")
        h2 = hash_password("password")
        assert h1 != h2  # bcrypt adds random salt

    def test_empty_password(self):
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("notempty", hashed) is False


class TestJWTTokens:
    @patch("app.core.security.settings")
    def test_access_token_roundtrip(self, mock_settings):
        mock_settings.SECRET_KEY = "test-secret"
        mock_settings.ALGORITHM = "HS256"
        mock_settings.ACCESS_TOKEN_EXPIRE_MINUTES = 60
        token = create_access_token("user123")
        payload = decode_access_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["type"] == "access"

    @patch("app.core.security.settings")
    def test_refresh_token_roundtrip(self, mock_settings):
        mock_settings.SECRET_KEY = "test-secret"
        mock_settings.ALGORITHM = "HS256"
        mock_settings.REFRESH_TOKEN_EXPIRE_DAYS = 30
        token = create_refresh_token("user123")
        payload = decode_refresh_token(token)
        assert payload is not None
        assert payload["sub"] == "user123"
        assert payload["type"] == "refresh"

    @patch("app.core.security.settings")
    def test_invalid_token_returns_none(self, mock_settings):
        mock_settings.SECRET_KEY = "test-secret"
        mock_settings.ALGORITHM = "HS256"
        assert decode_access_token("invalid.token.here") is None
        assert decode_refresh_token("bad-token") is None

    @patch("app.core.security.settings")
    def test_wrong_token_type_access(self, mock_settings):
        mock_settings.SECRET_KEY = "test-secret"
        mock_settings.ALGORITHM = "HS256"
        mock_settings.REFRESH_TOKEN_EXPIRE_DAYS = 30
        refresh = create_refresh_token("user123")
        assert decode_access_token(refresh) is None

    @patch("app.core.security.settings")
    def test_wrong_token_type_refresh(self, mock_settings):
        mock_settings.SECRET_KEY = "test-secret"
        mock_settings.ALGORITHM = "HS256"
        mock_settings.ACCESS_TOKEN_EXPIRE_MINUTES = 60
        access = create_access_token("user123")
        assert decode_refresh_token(access) is None


class TestDatabase:
    @pytest.mark.asyncio
    async def test_connect_and_get(self):
        """Test DB connect/close lifecycle."""
        from app.core import database as db_module
        mock_db = AsyncMock()
        mock_db.users.create_index = AsyncMock()
        mock_db.documents.create_index = AsyncMock()
        mock_db.media.create_index = AsyncMock()
        mock_db.chat_sessions.create_index = AsyncMock()

        mock_client = MagicMock()
        mock_client.__getitem__ = MagicMock(return_value=mock_db)

        with patch("app.core.database.AsyncIOMotorClient", return_value=mock_client):
            await db_module.connect_db()
            db = db_module.get_database()
            assert db is not None
            await db_module.close_db()

    def test_get_database_before_connect_raises(self):
        from app.core import database as db_module
        original = db_module._client
        db_module._client = None
        with pytest.raises(RuntimeError, match="Database not connected"):
            db_module.get_database()
        db_module._client = original


class TestRedis:
    @pytest.mark.asyncio
    async def test_connect_and_get(self):
        from app.core import redis as redis_module
        mock_redis = MagicMock()
        with patch("app.core.redis.aioredis.from_url", return_value=mock_redis):
            await redis_module.connect_redis()
            r = redis_module.get_redis()
            assert r == mock_redis
            redis_module._redis = MagicMock()
            redis_module._redis.close = AsyncMock()
            await redis_module.close_redis()

    def test_get_redis_before_connect_raises(self):
        from app.core import redis as redis_module
        original = redis_module._redis
        redis_module._redis = None
        with pytest.raises(RuntimeError, match="Redis not connected"):
            redis_module.get_redis()
        redis_module._redis = original
