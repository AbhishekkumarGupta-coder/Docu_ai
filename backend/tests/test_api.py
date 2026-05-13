"""Tests for API endpoints — auth, documents, media, chat."""
import pytest
import io
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime
from bson import ObjectId


def make_pdf(text="Test content"):
    """Create a minimal real PDF using reportlab."""
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.drawString(100, 700, text)
    c.save()
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
class TestHealthCheck:
    @pytest.mark.asyncio
    async def test_health_returns_ok(self, async_client):
        response = await async_client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


# ---------------------------------------------------------------------------
# Auth API
# ---------------------------------------------------------------------------
class TestAuthAPI:
    @pytest.mark.asyncio
    async def test_register_success(self, async_client, fake_db):
        response = await async_client.post("/api/v1/auth/register", json={
            "email": "newuser@example.com",
            "password": "password123",
            "name": "New User",
        })
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, async_client, fake_db):
        payload = {"email": "dup@example.com", "password": "password123", "name": "User"}
        await async_client.post("/api/v1/auth/register", json=payload)
        response = await async_client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 409

    @pytest.mark.asyncio
    async def test_register_weak_password_rejected(self, async_client):
        response = await async_client.post("/api/v1/auth/register", json={
            "email": "weak@example.com",
            "password": "short",
            "name": "User",
        })
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_login_success(self, async_client, fake_db):
        # Register first
        await async_client.post("/api/v1/auth/register", json={
            "email": "login@example.com",
            "password": "password123",
            "name": "Login User",
        })
        response = await async_client.post("/api/v1/auth/login", json={
            "email": "login@example.com",
            "password": "password123",
        })
        assert response.status_code == 200
        assert "access_token" in response.json()

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, async_client, fake_db):
        await async_client.post("/api/v1/auth/register", json={
            "email": "wrong@example.com",
            "password": "correctpassword",
            "name": "User",
        })
        response = await async_client.post("/api/v1/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, async_client):
        response = await async_client.post("/api/v1/auth/login", json={
            "email": "nobody@example.com",
            "password": "anything",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_token_success(self, async_client):
        reg = await async_client.post("/api/v1/auth/register", json={
            "email": "refresh@example.com",
            "password": "password123",
            "name": "Refresh User",
        })
        refresh_token = reg.json()["refresh_token"]
        response = await async_client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh_token,
        })
        assert response.status_code == 200
        assert "access_token" in response.json()

    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self, async_client):
        response = await async_client.post("/api/v1/auth/refresh", json={
            "refresh_token": "bad.token.here",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_me(self, async_client):
        response = await async_client.get("/api/v1/auth/me")
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["name"] == "Test User"


# ---------------------------------------------------------------------------
# Documents API
# ---------------------------------------------------------------------------
class TestDocumentsAPI:
    @pytest.mark.asyncio
    async def test_list_empty(self, async_client):
        response = await async_client.get("/api/v1/documents/")
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    @patch("app.api.documents.summarize_text", new_callable=AsyncMock, return_value="Test summary.")
    @patch("app.api.documents.add_chunks_to_index", new_callable=AsyncMock, return_value=5)
    async def test_upload_pdf_success(self, mock_embed, mock_summ, async_client):
        response = await async_client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.pdf", make_pdf("Test document content"), "application/pdf")},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["filename"] == "test.pdf"
        assert data["page_count"] >= 1
        assert data["summary"] == "Test summary."
        assert "id" in data

    @pytest.mark.asyncio
    async def test_upload_wrong_type_rejected(self, async_client):
        response = await async_client.post(
            "/api/v1/documents/upload",
            files={"file": ("image.png", b"fake-png-data", "image/png")},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    @patch("app.api.documents.summarize_text", new_callable=AsyncMock, return_value="Summary")
    @patch("app.api.documents.add_chunks_to_index", new_callable=AsyncMock, return_value=3)
    async def test_get_document(self, mock_embed, mock_summ, async_client, fake_db, test_user_id):
        # Upload then retrieve
        upload_resp = await async_client.post(
            "/api/v1/documents/upload",
            files={"file": ("get_test.pdf", make_pdf("Get test"), "application/pdf")},
        )
        doc_id = upload_resp.json()["id"]
        response = await async_client.get(f"/api/v1/documents/{doc_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == doc_id

    @pytest.mark.asyncio
    async def test_get_nonexistent_document(self, async_client):
        response = await async_client.get(f"/api/v1/documents/{str(ObjectId())}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    @patch("app.api.documents.summarize_text", new_callable=AsyncMock, return_value="Summary")
    @patch("app.api.documents.add_chunks_to_index", new_callable=AsyncMock, return_value=3)
    async def test_delete_document(self, mock_embed, mock_summ, async_client):
        upload_resp = await async_client.post(
            "/api/v1/documents/upload",
            files={"file": ("del_test.pdf", make_pdf("Delete test"), "application/pdf")},
        )
        doc_id = upload_resp.json()["id"]
        del_resp = await async_client.delete(f"/api/v1/documents/{doc_id}")
        assert del_resp.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_nonexistent_document(self, async_client):
        response = await async_client.delete(f"/api/v1/documents/{str(ObjectId())}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    @patch("app.api.documents.summarize_text", new_callable=AsyncMock, return_value="S")
    @patch("app.api.documents.add_chunks_to_index", new_callable=AsyncMock, return_value=2)
    async def test_list_with_documents(self, mock_e, mock_s, async_client):
        await async_client.post(
            "/api/v1/documents/upload",
            files={"file": ("list1.pdf", make_pdf("List test 1"), "application/pdf")},
        )
        await async_client.post(
            "/api/v1/documents/upload",
            files={"file": ("list2.pdf", make_pdf("List test 2"), "application/pdf")},
        )
        response = await async_client.get("/api/v1/documents/")
        assert response.status_code == 200
        assert len(response.json()) >= 2


# ---------------------------------------------------------------------------
# Media API
# ---------------------------------------------------------------------------
class TestMediaAPI:
    @pytest.mark.asyncio
    async def test_list_empty(self, async_client):
        response = await async_client.get("/api/v1/media/")
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    @patch("app.api.media.summarize_text", new_callable=AsyncMock, return_value="Media summary")
    @patch("app.api.media.add_chunks_to_index", new_callable=AsyncMock, return_value=3)
    @patch("app.api.media.transcribe_media", new_callable=AsyncMock)
    async def test_upload_audio_success(self, mock_transcribe, mock_embed, mock_summ, async_client):
        mock_transcribe.return_value = {
            "transcript": "Hello this is a test audio.",
            "timestamps": [{"start_seconds": 0, "end_seconds": 5, "text": "Hello", "topic": "intro"}],
            "duration_seconds": 5.0,
            "media_type": "audio",
        }
        response = await async_client.post(
            "/api/v1/media/upload",
            files={"file": ("audio.mp3", b"fake-audio-bytes", "audio/mpeg")},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["filename"] == "audio.mp3"
        assert data["media_type"] == "audio"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_upload_unsupported_type_rejected(self, async_client):
        response = await async_client.post(
            "/api/v1/media/upload",
            files={"file": ("doc.txt", b"text content", "text/plain")},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    @patch("app.api.media.summarize_text", new_callable=AsyncMock, return_value="Summary")
    @patch("app.api.media.add_chunks_to_index", new_callable=AsyncMock, return_value=2)
    @patch("app.api.media.transcribe_media", new_callable=AsyncMock)
    async def test_get_media(self, mock_transcribe, mock_embed, mock_summ, async_client):
        mock_transcribe.return_value = {
            "transcript": "Test transcript",
            "timestamps": [],
            "duration_seconds": 10.0,
            "media_type": "audio",
        }
        upload = await async_client.post(
            "/api/v1/media/upload",
            files={"file": ("get_audio.mp3", b"data", "audio/mpeg")},
        )
        media_id = upload.json()["id"]
        response = await async_client.get(f"/api/v1/media/{media_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == media_id
        assert data["transcript"] == "Test transcript"

    @pytest.mark.asyncio
    async def test_get_nonexistent_media(self, async_client):
        response = await async_client.get(f"/api/v1/media/{str(ObjectId())}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    @patch("app.api.media.summarize_text", new_callable=AsyncMock, return_value="Summary")
    @patch("app.api.media.add_chunks_to_index", new_callable=AsyncMock, return_value=2)
    @patch("app.api.media.transcribe_media", new_callable=AsyncMock)
    async def test_delete_media(self, mock_transcribe, mock_embed, mock_summ, async_client):
        mock_transcribe.return_value = {
            "transcript": "text", "timestamps": [], "duration_seconds": 5.0, "media_type": "audio",
        }
        upload = await async_client.post(
            "/api/v1/media/upload",
            files={"file": ("del_audio.mp3", b"data", "audio/mpeg")},
        )
        media_id = upload.json()["id"]
        response = await async_client.delete(f"/api/v1/media/{media_id}")
        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_nonexistent_media(self, async_client):
        response = await async_client.delete(f"/api/v1/media/{str(ObjectId())}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    @patch("app.api.media.summarize_text", new_callable=AsyncMock, return_value="S")
    @patch("app.api.media.add_chunks_to_index", new_callable=AsyncMock, return_value=1)
    @patch("app.api.media.transcribe_media", new_callable=AsyncMock)
    async def test_stream_media(self, mock_transcribe, mock_embed, mock_summ, async_client):
        mock_transcribe.return_value = {
            "transcript": "Stream test", "timestamps": [], "duration_seconds": 3.0, "media_type": "audio",
        }
        upload = await async_client.post(
            "/api/v1/media/upload",
            files={"file": ("stream.mp3", b"audio-content-here", "audio/mpeg")},
        )
        media_id = upload.json()["id"]
        response = await async_client.get(f"/api/v1/media/{media_id}/stream")
        assert response.status_code == 200
        assert response.content == b"audio-content-here"


# ---------------------------------------------------------------------------
# Chat API
# ---------------------------------------------------------------------------
class TestChatAPI:
    @pytest.mark.asyncio
    async def test_list_sessions_empty(self, async_client):
        response = await async_client.get("/api/v1/chat/sessions")
        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_ask_question_creates_session(self, mock_qa, async_client):
        mock_qa.return_value = (
            "The answer to your question.",
            [{"doc_id": "d1", "chunk_index": 0, "score": 0.9, "text_preview": "context"}],
        )
        response = await async_client.post("/api/v1/chat/ask", json={
            "question": "What is machine learning?",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["answer"] == "The answer to your question."
        assert "session_id" in data

    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_ask_continues_existing_session(self, mock_qa, async_client):
        mock_qa.return_value = ("Answer 1", [])
        first = await async_client.post("/api/v1/chat/ask", json={"question": "First?"})
        session_id = first.json()["session_id"]

        mock_qa.return_value = ("Answer 2", [])
        response = await async_client.post("/api/v1/chat/ask", json={
            "question": "Follow up?",
            "session_id": session_id,
        })
        assert response.status_code == 200
        assert response.json()["session_id"] == session_id

    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_ask_with_media_ids(self, mock_qa, async_client, fake_db, test_user_id):
        media_id = str(ObjectId())
        # Pre-populate media with timestamps
        fake_db.media._docs[media_id] = {
            "_id": ObjectId(media_id),
            "user_id": test_user_id,
            "timestamps": [{"start_seconds": 5.0, "end_seconds": 15.0, "text": "AI discussion", "topic": "AI"}],
            "transcript": "This is about AI.",
        }
        mock_qa.return_value = ("Answer about media", [])

        with patch("app.api.chat.extract_timestamps_for_topic", new_callable=AsyncMock, return_value=[]):
            response = await async_client.post("/api/v1/chat/ask", json={
                "question": "What is AI?",
                "media_ids": [media_id],
            })
        assert response.status_code == 200

    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_delete_session(self, mock_qa, async_client):
        mock_qa.return_value = ("Answer", [])
        create = await async_client.post("/api/v1/chat/ask", json={"question": "Q?"})
        session_id = create.json()["session_id"]

        del_resp = await async_client.delete(f"/api/v1/chat/sessions/{session_id}")
        assert del_resp.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_nonexistent_session(self, async_client):
        response = await async_client.delete(f"/api/v1/chat/sessions/{str(ObjectId())}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_list_sessions_shows_created(self, mock_qa, async_client):
        mock_qa.return_value = ("Answer", [])
        await async_client.post("/api/v1/chat/ask", json={"question": "List me?"})
        response = await async_client.get("/api/v1/chat/sessions")
        assert response.status_code == 200
        assert len(response.json()) >= 1

    @pytest.mark.asyncio
    @patch("app.api.chat.summarize_multiple", new_callable=AsyncMock, return_value="Combined summary")
    async def test_summarize_documents(self, mock_summ, async_client, fake_db, test_user_id):
        doc_id = str(ObjectId())
        fake_db.documents._docs[doc_id] = {
            "_id": ObjectId(doc_id),
            "user_id": test_user_id,
            "filename": "report.pdf",
            "summary": "Document summary text",
        }
        response = await async_client.post("/api/v1/chat/summarize", json={
            "document_ids": [doc_id],
            "media_ids": [],
        })
        assert response.status_code == 200
        data = response.json()
        assert data["summary"] == "Combined summary"

    @pytest.mark.asyncio
    async def test_summarize_no_content_raises(self, async_client):
        response = await async_client.post("/api/v1/chat/summarize", json={
            "document_ids": [str(ObjectId())],
            "media_ids": [],
        })
        assert response.status_code == 404

    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_ask_empty_question_rejected(self, mock_qa, async_client):
        response = await async_client.post("/api/v1/chat/ask", json={"question": ""})
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# Chat SSE stream endpoint + dependencies coverage
# ---------------------------------------------------------------------------
class TestChatStreamAPI:
    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_ask_stream_returns_sse(self, mock_qa, async_client):
        """SSE stream endpoint should return event-stream content."""
        async def _fake_stream():
            for token in ["Hello", " World"]:
                yield MagicMock(choices=[MagicMock(delta=MagicMock(content=token))])

        mock_qa.return_value = (_fake_stream(), [])

        response = await async_client.post("/api/v1/chat/ask/stream", json={
            "question": "Stream test?",
        })
        # SSE endpoint returns 200 with text/event-stream
        assert response.status_code == 200

    @pytest.mark.asyncio
    @patch("app.api.chat.answer_question", new_callable=AsyncMock)
    async def test_ask_stream_with_session(self, mock_qa, async_client):
        """Stream with existing session_id loads chat history."""
        # Reset SSE AppStatus event loop binding to avoid cross-test contamination
        try:
            from sse_starlette.sse import AppStatus
            import asyncio
            AppStatus.should_exit_event = asyncio.Event()
        except Exception:
            pass

        # Create a session first (non-stream)
        mock_qa.return_value = ("First answer", [])
        first = await async_client.post("/api/v1/chat/ask", json={"question": "First?"})
        session_id = first.json()["session_id"]

        async def _fake_stream():
            yield MagicMock(choices=[MagicMock(delta=MagicMock(content="Streaming!"))])

        mock_qa.return_value = (_fake_stream(), [])
        response = await async_client.post("/api/v1/chat/ask/stream", json={
            "question": "Follow up stream?",
            "session_id": session_id,
        })
        assert response.status_code == 200


class TestMainApp:
    @pytest.mark.asyncio
    async def test_app_lifespan(self):
        """Test the FastAPI lifespan runs without error."""
        from app.main import lifespan, app
        with patch("app.main.connect_db", new_callable=AsyncMock), \
             patch("app.main.connect_redis", new_callable=AsyncMock), \
             patch("app.main.close_redis", new_callable=AsyncMock), \
             patch("app.main.close_db", new_callable=AsyncMock):
            async with lifespan(app):
                pass  # Should not raise


class TestDependencies:
    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(self, fake_db):
        """get_current_user raises 401 on bad token."""
        from fastapi import HTTPException
        from fastapi.security import HTTPAuthorizationCredentials
        from app.core.dependencies import get_current_user

        bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad.token")
        with patch("app.core.dependencies.get_database", return_value=fake_db):
            with pytest.raises(HTTPException) as exc:
                await get_current_user(credentials=bad_creds)
            assert exc.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_missing_sub(self):
        """get_current_user raises 401 if token has no sub."""
        from fastapi import HTTPException
        from fastapi.security import HTTPAuthorizationCredentials
        from app.core.dependencies import get_current_user

        with patch("app.core.dependencies.decode_access_token", return_value={"type": "access"}):
            creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="some.token")
            with pytest.raises(HTTPException) as exc:
                await get_current_user(credentials=creds)
            assert exc.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_user_not_in_db(self, fake_db):
        """get_current_user raises 401 if user doesn't exist in DB."""
        from fastapi import HTTPException
        from fastapi.security import HTTPAuthorizationCredentials
        from app.core.dependencies import get_current_user
        from bson import ObjectId

        with patch("app.core.dependencies.decode_access_token", return_value={"sub": str(ObjectId()), "type": "access"}), \
             patch("app.core.dependencies.get_database", return_value=fake_db):
            creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="good.token")
            with pytest.raises(HTTPException) as exc:
                await get_current_user(credentials=creds)
            assert exc.value.status_code == 401
