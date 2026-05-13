"""Tests for all services — PDF, chunking, embedding, QA, summarization, timestamps, transcription, cache."""
import pytest
import json
import numpy as np
from unittest.mock import patch, AsyncMock, MagicMock, mock_open


# ---------------------------------------------------------------------------
# PDF Service
# ---------------------------------------------------------------------------
class TestPdfService:
    def test_extract_text_basic(self):
        """Test PDF extraction with a real minimal PDF from reportlab."""
        import io
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from app.services.pdf_service import extract_text_from_pdf

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        c.drawString(100, 700, "Hello DocuAI Test")
        c.save()
        result = extract_text_from_pdf(buf.getvalue())

        assert result["page_count"] == 1
        assert len(result["pages"]) == 1
        assert isinstance(result["full_text"], str)
        assert result["pages"][0]["page_num"] == 1

    def test_extract_multi_page(self):
        import io
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from app.services.pdf_service import extract_text_from_pdf

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        c.drawString(100, 700, "Page one content")
        c.showPage()
        c.drawString(100, 700, "Page two content")
        c.save()
        result = extract_text_from_pdf(buf.getvalue())

        assert result["page_count"] == 2
        assert len(result["pages"]) == 2


# ---------------------------------------------------------------------------
# Chunking Service
# ---------------------------------------------------------------------------
class TestChunkingService:
    def test_empty_text_returns_empty(self):
        from app.services.chunking_service import chunk_text
        assert chunk_text("") == []
        assert chunk_text("   ") == []

    def test_single_short_paragraph(self):
        from app.services.chunking_service import chunk_text
        chunks = chunk_text("Short text.", chunk_size=1000)
        assert len(chunks) == 1
        assert chunks[0]["text"] == "Short text."
        assert chunks[0]["index"] == 0

    def test_multiple_paragraphs_chunked(self):
        from app.services.chunking_service import chunk_text
        text = "Para one.\n\nPara two.\n\nPara three.\n\nPara four."
        chunks = chunk_text(text, chunk_size=30, chunk_overlap=0)
        assert len(chunks) >= 2
        assert all("text" in c for c in chunks)
        assert all("index" in c for c in chunks)
        assert all("start_char" in c for c in chunks)

    def test_long_paragraph_split_by_sentences(self):
        from app.services.chunking_service import chunk_text
        text = "First sentence is here. Second sentence follows. Third sentence ends."
        chunks = chunk_text(text, chunk_size=30, chunk_overlap=5)
        assert len(chunks) >= 1

    def test_chunk_has_correct_structure(self):
        from app.services.chunking_service import chunk_text
        chunks = chunk_text("Hello world.", chunk_size=1000)
        assert "text" in chunks[0]
        assert "index" in chunks[0]
        assert "start_char" in chunks[0]
        assert "end_char" in chunks[0]

    def test_split_into_sentences(self):
        from app.services.chunking_service import _split_into_sentences
        sentences = _split_into_sentences("Hello world! How are you? I am fine.")
        assert len(sentences) >= 2


# ---------------------------------------------------------------------------
# Embedding Service
# ---------------------------------------------------------------------------
class TestEmbeddingService:
    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_add_and_search(self, mock_embed):
        from app.services.embedding_service import (
            add_chunks_to_index, search_similar, clear_user_index,
        )
        dim = 8
        mock_embed.return_value = [np.random.randn(dim).tolist() for _ in range(3)]

        chunks = [
            {"text": "AI is great", "index": 0, "start_char": 0, "end_char": 11},
            {"text": "ML is fun", "index": 1, "start_char": 12, "end_char": 21},
            {"text": "DL is deep", "index": 2, "start_char": 22, "end_char": 32},
        ]
        count = await add_chunks_to_index("user1", "doc1", chunks)
        assert count == 3

        mock_embed.return_value = [np.random.randn(dim).tolist()]
        results = await search_similar("user1", "artificial intelligence")
        assert len(results) > 0
        assert "doc_id" in results[0]
        assert "score" in results[0]
        clear_user_index("user1")

    @pytest.mark.asyncio
    async def test_search_empty_user(self):
        from app.services.embedding_service import search_similar, clear_user_index
        clear_user_index("nonexistent_user_xyz")
        results = await search_similar("nonexistent_user_xyz", "test query")
        assert results == []

    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_search_with_doc_filter(self, mock_embed):
        from app.services.embedding_service import (
            add_chunks_to_index, search_similar, clear_user_index,
        )
        dim = 8
        mock_embed.return_value = [np.random.randn(dim).tolist() for _ in range(2)]
        chunks_a = [{"text": "doc A text", "index": 0, "start_char": 0, "end_char": 10}]
        chunks_b = [{"text": "doc B text", "index": 0, "start_char": 0, "end_char": 10}]

        await add_chunks_to_index("user2", "docA", chunks_a)
        mock_embed.return_value = [np.random.randn(dim).tolist() for _ in range(1)]
        await add_chunks_to_index("user2", "docB", chunks_b)

        mock_embed.return_value = [np.random.randn(dim).tolist()]
        results = await search_similar("user2", "query", doc_ids=["docA"])
        assert all(r["doc_id"] == "docA" for r in results)
        clear_user_index("user2")

    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_add_empty_chunks(self, mock_embed):
        from app.services.embedding_service import add_chunks_to_index
        count = await add_chunks_to_index("user3", "doc1", [])
        assert count == 0

    def test_remove_document_from_index(self):
        from app.services.embedding_service import remove_document_from_index, clear_user_index
        # Should not raise on missing user
        result = remove_document_from_index("nonexistent", "doc1")
        assert result == 0

    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_remove_document(self, mock_embed):
        from app.services.embedding_service import (
            add_chunks_to_index, remove_document_from_index, clear_user_index,
        )
        dim = 8
        mock_embed.return_value = [np.random.randn(dim).tolist()]
        await add_chunks_to_index("user4", "doc_to_remove", [
            {"text": "text", "index": 0, "start_char": 0, "end_char": 4}
        ])
        removed = remove_document_from_index("user4", "doc_to_remove")
        assert removed == 1
        clear_user_index("user4")

    def test_clear_user_index(self):
        from app.services.embedding_service import clear_user_index, _indexes
        _indexes["test_user_clear"] = {"index": MagicMock(), "metadata": []}
        clear_user_index("test_user_clear")
        assert "test_user_clear" not in _indexes


# ---------------------------------------------------------------------------
# Summarization Service
# ---------------------------------------------------------------------------
class TestSummarizationService:
    @pytest.mark.asyncio
    @patch("app.services.summarization_service.chat_completion")
    async def test_summarize_text(self, mock_chat):
        from app.services.summarization_service import summarize_text
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="A concise summary."))]
        mock_chat.return_value = mock_response

        result = await summarize_text("Long document text here...")
        assert result == "A concise summary."
        mock_chat.assert_called_once()

    @pytest.mark.asyncio
    async def test_summarize_empty_text(self):
        from app.services.summarization_service import summarize_text
        result = await summarize_text("")
        assert "No content" in result

    @pytest.mark.asyncio
    async def test_summarize_whitespace_only(self):
        from app.services.summarization_service import summarize_text
        result = await summarize_text("   ")
        assert "No content" in result

    @pytest.mark.asyncio
    @patch("app.services.summarization_service.chat_completion")
    async def test_summarize_truncates_long_text(self, mock_chat):
        from app.services.summarization_service import summarize_text
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Summary"))]
        mock_chat.return_value = mock_response

        long_text = "x" * 200_000
        result = await summarize_text(long_text)
        # Should not raise; truncation happens internally
        assert result == "Summary"

    @pytest.mark.asyncio
    @patch("app.services.summarization_service.summarize_text")
    async def test_summarize_multiple(self, mock_summ):
        from app.services.summarization_service import summarize_multiple
        mock_summ.return_value = "Combined summary."
        items = [
            {"title": "Doc 1", "content": "Content 1"},
            {"title": "Doc 2", "content": "Content 2"},
        ]
        result = await summarize_multiple(items)
        assert result == "Combined summary."

    @pytest.mark.asyncio
    async def test_summarize_multiple_empty(self):
        from app.services.summarization_service import summarize_multiple
        result = await summarize_multiple([])
        assert "No content" in result

    @pytest.mark.asyncio
    @patch("app.services.summarization_service.chat_completion")
    async def test_summarize_with_context(self, mock_chat):
        from app.services.summarization_service import summarize_text
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Transcript summary."))]
        mock_chat.return_value = mock_response
        result = await summarize_text("audio transcript text", context="transcript")
        assert result == "Transcript summary."


# ---------------------------------------------------------------------------
# Q&A Service
# ---------------------------------------------------------------------------
class TestQAService:
    @pytest.mark.asyncio
    @patch("app.services.qa_service.chat_completion")
    @patch("app.services.qa_service.search_similar")
    async def test_answer_with_context(self, mock_search, mock_chat):
        from app.services.qa_service import answer_question
        mock_search.return_value = [
            {"text": "AI is artificial intelligence", "doc_id": "doc1",
             "chunk_index": 0, "score": 0.9}
        ]
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="The answer is 42."))]
        mock_chat.return_value = mock_response

        answer, sources = await answer_question("user1", "What is AI?")
        assert answer == "The answer is 42."
        assert len(sources) == 1
        assert sources[0]["doc_id"] == "doc1"

    @pytest.mark.asyncio
    @patch("app.services.qa_service.chat_completion")
    @patch("app.services.qa_service.search_similar")
    async def test_answer_no_context(self, mock_search, mock_chat):
        from app.services.qa_service import answer_question
        mock_search.return_value = []
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="I don't know."))]
        mock_chat.return_value = mock_response

        answer, sources = await answer_question("user1", "What is the meaning of life?")
        assert answer == "I don't know."
        assert sources == []

    @pytest.mark.asyncio
    @patch("app.services.qa_service.chat_completion")
    @patch("app.services.qa_service.search_similar")
    async def test_answer_with_history(self, mock_search, mock_chat):
        from app.services.qa_service import answer_question
        mock_search.return_value = []
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Continued answer."))]
        mock_chat.return_value = mock_response

        history = [
            {"role": "user", "content": "First question"},
            {"role": "assistant", "content": "First answer"},
        ]
        answer, _ = await answer_question("user1", "Follow up?", chat_history=history)
        assert answer == "Continued answer."

    @pytest.mark.asyncio
    @patch("app.services.qa_service.chat_completion")
    @patch("app.services.qa_service.search_similar")
    async def test_answer_with_doc_and_media_ids(self, mock_search, mock_chat):
        from app.services.qa_service import answer_question
        mock_search.return_value = [
            {"text": "content", "doc_id": "m1", "chunk_index": 0, "score": 0.8}
        ]
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Answer"))]
        mock_chat.return_value = mock_response

        answer, sources = await answer_question(
            "user1", "What happened?",
            document_ids=["d1"], media_ids=["m1"],
        )
        assert answer == "Answer"
        # search_similar called with combined ids
        call_kwargs = mock_search.call_args[1]
        assert "d1" in call_kwargs.get("doc_ids", [])

    @pytest.mark.asyncio
    @patch("app.services.qa_service.chat_completion")
    @patch("app.services.qa_service.search_similar")
    async def test_answer_streaming(self, mock_search, mock_chat):
        from app.services.qa_service import answer_question

        async def _fake_stream(*args, **kwargs):
            for token in ["Hello", " World"]:
                yield MagicMock(choices=[MagicMock(delta=MagicMock(content=token))])

        mock_search.return_value = []
        mock_chat.return_value = _fake_stream()

        result, sources = await answer_question("user1", "Question?", stream=True)
        # In stream mode, result is the raw response (generator)
        assert result is not None


# ---------------------------------------------------------------------------
# Timestamp Service
# ---------------------------------------------------------------------------
class TestTimestampService:
    @pytest.mark.asyncio
    async def test_empty_timestamps_returns_empty(self):
        from app.services.timestamp_service import extract_timestamps_for_topic
        result = await extract_timestamps_for_topic("transcript text", [], "AI")
        assert result == []

    @pytest.mark.asyncio
    async def test_keyword_match_returns_immediately(self):
        from app.services.timestamp_service import extract_timestamps_for_topic
        timestamps = [
            {"start_seconds": 10.0, "end_seconds": 20.0, "text": "This is about AI and ML", "topic": "AI"},
            {"start_seconds": 30.0, "end_seconds": 40.0, "text": "This is about cooking", "topic": "Food"},
        ]
        result = await extract_timestamps_for_topic("transcript", timestamps, "AI")
        assert len(result) >= 1
        assert result[0]["start_seconds"] == 10.0

    @pytest.mark.asyncio
    @patch("app.services.timestamp_service.chat_completion")
    async def test_gemini_fallback_for_no_keyword(self, mock_chat):
        from app.services.timestamp_service import extract_timestamps_for_topic
        timestamps = [
            {"start_seconds": 5.0, "end_seconds": 15.0, "text": "Discussion about neural networks", "topic": "Neural nets"},
        ]
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content=json.dumps([
            {"start_seconds": 5.0, "end_seconds": 15.0, "text": "Neural networks", "relevance": "high"}
        ])))]
        mock_chat.return_value = mock_response

        result = await extract_timestamps_for_topic("transcript", timestamps, "deep learning")
        assert isinstance(result, list)

    @pytest.mark.asyncio
    @patch("app.services.timestamp_service.chat_completion")
    async def test_invalid_json_returns_empty(self, mock_chat):
        from app.services.timestamp_service import extract_timestamps_for_topic
        timestamps = [{"start_seconds": 5.0, "end_seconds": 15.0, "text": "some text", "topic": "xyz"}]
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="not valid json at all"))]
        mock_chat.return_value = mock_response

        result = await extract_timestamps_for_topic("text", timestamps, "unrelated topic")
        assert isinstance(result, list)

    @pytest.mark.asyncio
    @patch("app.services.timestamp_service.chat_completion")
    async def test_markdown_fenced_json(self, mock_chat):
        from app.services.timestamp_service import extract_timestamps_for_topic
        timestamps = [{"start_seconds": 1.0, "end_seconds": 5.0, "text": "something", "topic": "other"}]
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content='```json\n[{"start_seconds": 1.0}]\n```'))]
        mock_chat.return_value = mock_response

        result = await extract_timestamps_for_topic("text", timestamps, "something else")
        assert isinstance(result, list)

    @pytest.mark.asyncio
    @patch("app.services.timestamp_service.chat_completion")
    async def test_non_list_response_returns_empty(self, mock_chat):
        from app.services.timestamp_service import extract_timestamps_for_topic
        timestamps = [{"start_seconds": 1.0, "end_seconds": 5.0, "text": "foo", "topic": "bar"}]
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content='{"key": "value"}'))]
        mock_chat.return_value = mock_response

        result = await extract_timestamps_for_topic("text", timestamps, "nope")
        assert result == []


# ---------------------------------------------------------------------------
# Transcription Service
# ---------------------------------------------------------------------------
class TestTranscriptionService:
    @pytest.mark.asyncio
    @patch("app.services.transcription_service.transcribe_with_gemini")
    async def test_transcribe_audio(self, mock_transcribe):
        from app.services.transcription_service import transcribe_media
        mock_transcribe.return_value = {
            "transcript": "Hello world this is a test.",
            "timestamps": [{"start_seconds": 0.0, "end_seconds": 5.0, "text": "Hello world", "topic": "intro"}],
            "duration_seconds": 5.0,
        }
        result = await transcribe_media(b"fake-audio-bytes", "audio.mp3")
        assert result["transcript"] == "Hello world this is a test."
        assert result["duration_seconds"] == 5.0
        assert result["media_type"] == "audio"

    @pytest.mark.asyncio
    @patch("app.services.transcription_service.transcribe_with_gemini")
    async def test_transcribe_video(self, mock_transcribe):
        from app.services.transcription_service import transcribe_media
        mock_transcribe.return_value = {
            "transcript": "Video transcript.",
            "timestamps": [],
            "duration_seconds": 120.0,
        }
        result = await transcribe_media(b"fake-video-bytes", "video.mp4")
        assert result["media_type"] == "video"

    @pytest.mark.asyncio
    async def test_unsupported_extension_raises(self):
        from app.services.transcription_service import transcribe_media
        with pytest.raises(ValueError, match="Unsupported media type"):
            await transcribe_media(b"data", "document.pdf")


# ---------------------------------------------------------------------------
# Gemini Client
# ---------------------------------------------------------------------------
class TestGeminiClient:
    @pytest.mark.asyncio
    @patch("app.services.gemini_client.AsyncOpenAI")
    async def test_chat_completion_non_stream(self, mock_cls):
        from app.services.gemini_client import chat_completion
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Test response"))]
        instance = AsyncMock()
        instance.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = instance

        result = await chat_completion([{"role": "user", "content": "Hello"}])
        assert result.choices[0].message.content == "Test response"

    @pytest.mark.asyncio
    @patch("app.services.gemini_client.AsyncOpenAI")
    async def test_chat_completion_stream(self, mock_cls):
        from app.services.gemini_client import chat_completion

        async def fake_stream():
            for token in ["Hello", " world"]:
                yield MagicMock(choices=[MagicMock(delta=MagicMock(content=token))])

        instance = AsyncMock()
        instance.chat.completions.create = AsyncMock(return_value=fake_stream())
        mock_cls.return_value = instance

        result = await chat_completion([{"role": "user", "content": "Hi"}], stream=True)
        # stream=True returns raw async generator
        assert result is not None

    @pytest.mark.asyncio
    @patch("app.services.gemini_client.AsyncOpenAI")
    async def test_get_embeddings(self, mock_cls):
        from app.services.gemini_client import get_embeddings
        mock_embedding = MagicMock()
        mock_embedding.data = [
            MagicMock(embedding=[0.1, 0.2, 0.3]),
            MagicMock(embedding=[0.4, 0.5, 0.6]),
        ]
        instance = AsyncMock()
        instance.embeddings.create = AsyncMock(return_value=mock_embedding)
        mock_cls.return_value = instance

        result = await get_embeddings(["text one", "text two"])
        assert len(result) == 2
        assert result[0] == [0.1, 0.2, 0.3]

    @pytest.mark.asyncio
    @patch("app.services.gemini_client.AsyncOpenAI")
    async def test_transcribe_with_gemini_valid_json(self, mock_cls):
        from app.services.gemini_client import transcribe_with_gemini
        expected = {"transcript": "Hello", "timestamps": [], "duration_seconds": 10.0}
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content=json.dumps(expected)))]
        instance = AsyncMock()
        instance.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = instance

        result = await transcribe_with_gemini(b"audio", "test.mp3", "audio")
        assert result["transcript"] == "Hello"
        assert result["duration_seconds"] == 10.0

    @pytest.mark.asyncio
    @patch("app.services.gemini_client.AsyncOpenAI")
    async def test_transcribe_markdown_fenced(self, mock_cls):
        from app.services.gemini_client import transcribe_with_gemini
        json_str = json.dumps({"transcript": "Hi", "timestamps": [], "duration_seconds": 5.0})
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content=f"```json\n{json_str}\n```"))]
        instance = AsyncMock()
        instance.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = instance

        result = await transcribe_with_gemini(b"audio", "test.mp3", "audio")
        assert result["transcript"] == "Hi"

    @pytest.mark.asyncio
    @patch("app.services.gemini_client.AsyncOpenAI")
    async def test_transcribe_invalid_json_fallback(self, mock_cls):
        from app.services.gemini_client import transcribe_with_gemini
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="not json at all"))]
        instance = AsyncMock()
        instance.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = instance

        result = await transcribe_with_gemini(b"audio", "test.mp3", "audio")
        assert "transcript" in result
        assert result["timestamps"] == []

    @pytest.mark.asyncio
    @patch("app.services.gemini_client.AsyncOpenAI")
    async def test_transcribe_video_type(self, mock_cls):
        from app.services.gemini_client import transcribe_with_gemini
        expected = {"transcript": "Video text", "timestamps": [], "duration_seconds": 60.0}
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content=json.dumps(expected)))]
        instance = AsyncMock()
        instance.chat.completions.create = AsyncMock(return_value=mock_response)
        mock_cls.return_value = instance

        result = await transcribe_with_gemini(b"video", "test.mp4", "video")
        assert result["transcript"] == "Video text"


# ---------------------------------------------------------------------------
# Cache Service
# ---------------------------------------------------------------------------
class TestCacheService:
    @pytest.mark.asyncio
    @patch("app.services.cache_service.get_redis")
    async def test_get_cached_hit(self, mock_get_redis):
        from app.services.cache_service import get_cached
        redis_mock = AsyncMock()
        redis_mock.get.return_value = json.dumps({"key": "value"})
        mock_get_redis.return_value = redis_mock

        result = await get_cached("test:key")
        assert result == {"key": "value"}

    @pytest.mark.asyncio
    @patch("app.services.cache_service.get_redis")
    async def test_get_cached_miss(self, mock_get_redis):
        from app.services.cache_service import get_cached
        redis_mock = AsyncMock()
        redis_mock.get.return_value = None
        mock_get_redis.return_value = redis_mock

        result = await get_cached("missing:key")
        assert result is None

    @pytest.mark.asyncio
    @patch("app.services.cache_service.get_redis")
    async def test_set_cached(self, mock_get_redis):
        from app.services.cache_service import set_cached
        redis_mock = AsyncMock()
        mock_get_redis.return_value = redis_mock

        await set_cached("test:key", {"data": "value"}, ttl=60)
        redis_mock.setex.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.cache_service.get_redis")
    async def test_delete_cached(self, mock_get_redis):
        from app.services.cache_service import delete_cached
        redis_mock = AsyncMock()
        mock_get_redis.return_value = redis_mock

        await delete_cached("test:key")
        redis_mock.delete.assert_called_once_with("test:key")

    @pytest.mark.asyncio
    @patch("app.services.cache_service.get_redis")
    async def test_invalidate_pattern(self, mock_get_redis):
        from app.services.cache_service import invalidate_pattern
        redis_mock = AsyncMock()

        async def mock_scan(*args, **kwargs):
            for key in ["docuai:test:1", "docuai:test:2"]:
                yield key

        redis_mock.scan_iter = mock_scan
        mock_get_redis.return_value = redis_mock

        await invalidate_pattern("docuai:test:*")
        assert redis_mock.delete.call_count == 2

    def test_make_cache_key(self):
        from app.services.cache_service import make_cache_key
        key = make_cache_key("summary", "user1", "doc1")
        assert key == "docuai:summary:user1:doc1"

    def test_make_cache_key_single_arg(self):
        from app.services.cache_service import make_cache_key
        key = make_cache_key("session", "abc123")
        assert key == "docuai:session:abc123"


# ---------------------------------------------------------------------------
# Embedding Service — additional coverage for remove/rebuild path
# ---------------------------------------------------------------------------
class TestEmbeddingServiceAdvanced:
    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_remove_doc_keeps_others(self, mock_embed):
        """Remove one doc from index; the other doc's vectors stay."""
        from app.services.embedding_service import (
            add_chunks_to_index, remove_document_from_index,
            search_similar, clear_user_index, _indexes,
        )
        import numpy as np
        import faiss

        user_id = "rebuild_user"
        dim = 8

        # Add two docs
        mock_embed.return_value = [np.random.randn(dim).tolist()]
        await add_chunks_to_index(user_id, "keep_doc", [
            {"text": "keep this text", "index": 0, "start_char": 0, "end_char": 14}
        ])
        mock_embed.return_value = [np.random.randn(dim).tolist()]
        await add_chunks_to_index(user_id, "remove_doc", [
            {"text": "remove this text", "index": 0, "start_char": 0, "end_char": 16}
        ])

        assert _indexes[user_id]["index"].ntotal == 2

        removed = remove_document_from_index(user_id, "remove_doc")
        assert removed == 1
        assert _indexes[user_id]["index"].ntotal == 1
        assert all(m["doc_id"] == "keep_doc" for m in _indexes[user_id]["metadata"])
        clear_user_index(user_id)

    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_remove_only_doc_deletes_user_index(self, mock_embed):
        """When the only doc is removed, the entire user index is deleted."""
        from app.services.embedding_service import (
            add_chunks_to_index, remove_document_from_index, _indexes,
        )
        import numpy as np

        user_id = "solo_user"
        dim = 8
        mock_embed.return_value = [np.random.randn(dim).tolist()]
        await add_chunks_to_index(user_id, "only_doc", [
            {"text": "only doc text", "index": 0, "start_char": 0, "end_char": 13}
        ])
        removed = remove_document_from_index(user_id, "only_doc")
        assert removed == 1
        assert user_id not in _indexes

    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_remove_nonexistent_doc_returns_zero(self, mock_embed):
        from app.services.embedding_service import (
            add_chunks_to_index, remove_document_from_index, clear_user_index,
        )
        import numpy as np

        user_id = "noop_user"
        dim = 8
        mock_embed.return_value = [np.random.randn(dim).tolist()]
        await add_chunks_to_index(user_id, "real_doc", [
            {"text": "real text", "index": 0, "start_char": 0, "end_char": 9}
        ])
        removed = remove_document_from_index(user_id, "phantom_doc")
        assert removed == 0
        clear_user_index(user_id)

    @pytest.mark.asyncio
    @patch("app.services.embedding_service.get_embeddings")
    async def test_search_empty_index_for_existing_user(self, mock_embed):
        """User exists in _indexes but index.ntotal == 0."""
        from app.services.embedding_service import search_similar, _indexes
        import faiss

        user_id = "empty_index_user"
        _indexes[user_id] = {"index": faiss.IndexFlatIP(8), "metadata": []}
        results = await search_similar(user_id, "query")
        assert results == []
        del _indexes[user_id]
