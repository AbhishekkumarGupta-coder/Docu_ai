"""Tests for utility modules — text_utils and file_utils."""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi import HTTPException
from app.utils.text_utils import clean_text, truncate, format_seconds, extract_preview
from app.utils.file_utils import validate_file_extension, get_file_type, safe_filename


# --- text_utils ---
class TestCleanText:
    def test_removes_null_bytes(self):
        result = clean_text("hello\x00world")
        assert result == "hello world"

    def test_normalizes_whitespace(self):
        assert clean_text("hello   \n  world") == "hello world"

    def test_strips_edges(self):
        assert clean_text("  hello  ") == "hello"

    def test_empty_string(self):
        assert clean_text("") == ""

    def test_only_whitespace(self):
        assert clean_text("   \n\t  ") == ""

    def test_mixed_null_and_spaces(self):
        assert clean_text("a\x00 b") == "a b"


class TestTruncate:
    def test_short_text_unchanged(self):
        assert truncate("hello", 10) == "hello"

    def test_long_text_truncated(self):
        result = truncate("a" * 100, 50)
        assert len(result) == 51  # 50 + ellipsis
        assert result.endswith("…")

    def test_exact_length(self):
        assert truncate("hello", 5) == "hello"

    def test_default_max_length(self):
        text = "x" * 600
        result = truncate(text)
        assert len(result) <= 501

    def test_empty_string(self):
        assert truncate("") == ""


class TestFormatSeconds:
    def test_minutes_and_seconds(self):
        assert format_seconds(125) == "02:05"

    def test_with_hours(self):
        assert format_seconds(3661) == "01:01:01"

    def test_zero(self):
        assert format_seconds(0) == "00:00"

    def test_exactly_one_hour(self):
        assert format_seconds(3600) == "01:00:00"

    def test_float_input(self):
        assert format_seconds(90.7) == "01:30"


class TestExtractPreview:
    def test_short_text_unchanged(self):
        result = extract_preview("Hello world.", 300)
        assert result == "Hello world."

    def test_breaks_at_sentence_boundary(self):
        text = "First sentence. Second sentence. Third sentence is longer and exceeds the limit."
        result = extract_preview(text, 40)
        assert result.endswith(".")

    def test_long_text_with_ellipsis(self):
        text = "word " * 200
        result = extract_preview(text, 50)
        assert "…" in result or len(result) <= 51

    def test_empty_text(self):
        assert extract_preview("") == ""


# --- file_utils ---
class TestValidateFileExtension:
    def test_valid_pdf(self):
        with patch("app.utils.file_utils.settings") as m:
            m.ALLOWED_EXTENSIONS = ["pdf", "mp3", "mp4", "wav", "m4a", "webm", "ogg"]
            assert validate_file_extension("doc.pdf") == "pdf"

    def test_valid_mp3(self):
        with patch("app.utils.file_utils.settings") as m:
            m.ALLOWED_EXTENSIONS = ["pdf", "mp3", "mp4", "wav", "m4a", "webm", "ogg"]
            assert validate_file_extension("audio.mp3") == "mp3"

    def test_invalid_extension_raises(self):
        with patch("app.utils.file_utils.settings") as m:
            m.ALLOWED_EXTENSIONS = ["pdf", "mp3"]
            with pytest.raises(HTTPException) as exc:
                validate_file_extension("file.exe")
            assert exc.value.status_code == 400

    def test_no_extension_raises(self):
        with patch("app.utils.file_utils.settings") as m:
            m.ALLOWED_EXTENSIONS = ["pdf"]
            with pytest.raises(HTTPException) as exc:
                validate_file_extension("noext")
            assert exc.value.status_code == 400

    def test_uppercase_extension_normalized(self):
        with patch("app.utils.file_utils.settings") as m:
            m.ALLOWED_EXTENSIONS = ["pdf"]
            assert validate_file_extension("DOC.PDF") == "pdf"


class TestGetFileType:
    def test_document(self):
        assert get_file_type("pdf") == "document"

    def test_audio_types(self):
        for ext in ["mp3", "wav", "m4a", "ogg"]:
            assert get_file_type(ext) == "audio"

    def test_video_types(self):
        for ext in ["mp4", "webm"]:
            assert get_file_type(ext) == "video"

    def test_unknown(self):
        assert get_file_type("xyz") == "unknown"


class TestSafeFilename:
    def test_normal_filename(self):
        assert safe_filename("test.pdf") == "test.pdf"

    def test_spaces_replaced(self):
        assert safe_filename("my file.pdf") == "my_file.pdf"

    def test_path_traversal_blocked(self):
        result = safe_filename("../../etc/passwd")
        assert result == "passwd"
        assert ".." not in result

    def test_nested_path(self):
        result = safe_filename("/var/log/test.pdf")
        assert result == "test.pdf"


class TestValidateFileSize:
    @pytest.mark.asyncio
    async def test_valid_size(self):
        from app.utils.file_utils import validate_file_size
        mock_file = MagicMock()
        mock_file.read = AsyncMock(return_value=b"x" * 100)
        with patch("app.utils.file_utils.settings") as m:
            m.MAX_FILE_SIZE_MB = 1
            result = await validate_file_size(mock_file)
        assert result == b"x" * 100

    @pytest.mark.asyncio
    async def test_oversized_file_raises(self):
        from app.utils.file_utils import validate_file_size
        mock_file = MagicMock()
        mock_file.read = AsyncMock(return_value=b"x" * (2 * 1024 * 1024 + 1))
        with patch("app.utils.file_utils.settings") as m:
            m.MAX_FILE_SIZE_MB = 2
            with pytest.raises(HTTPException) as exc:
                await validate_file_size(mock_file)
            assert exc.value.status_code == 413
