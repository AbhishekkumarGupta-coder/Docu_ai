"""File validation and handling utilities."""
import os
from fastapi import UploadFile, HTTPException, status
from app.core.config import settings

MEDIA_EXTENSIONS = {"mp3", "mp4", "wav", "m4a", "webm", "ogg"}
DOCUMENT_EXTENSIONS = {"pdf"}


def validate_file_extension(filename: str) -> str:
    """Validate file extension and return it (lowercase, no dot)."""
    if not filename or "." not in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename must have an extension",
        )
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Extension '.{ext}' not allowed. Allowed: {settings.ALLOWED_EXTENSIONS}",
        )
    return ext


def get_file_type(ext: str) -> str:
    """Return 'document', 'audio', or 'video' based on extension."""
    if ext in DOCUMENT_EXTENSIONS:
        return "document"
    if ext in {"mp3", "wav", "m4a", "ogg"}:
        return "audio"
    if ext in {"mp4", "webm"}:
        return "video"
    return "unknown"


async def validate_file_size(file: UploadFile) -> bytes:
    """Read file content and validate it doesn't exceed size limit.
    Returns the raw bytes.
    """
    content = await file.read()
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB}MB",
        )
    return content


def safe_filename(filename: str) -> str:
    """Sanitize a filename to prevent path traversal."""
    return os.path.basename(filename).replace(" ", "_")
