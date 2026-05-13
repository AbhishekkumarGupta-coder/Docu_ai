"""Media models — audio/video upload and metadata."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class TimestampEntry(BaseModel):
    """A single timestamp marker within a media file."""
    start_seconds: float
    end_seconds: float
    text: str
    topic: str = ""


class MediaUploadResponse(BaseModel):
    """Returned after successful media upload and transcription."""
    id: str
    filename: str
    media_type: str  # "audio" or "video"
    duration_seconds: float
    transcript_preview: str
    summary: str
    created_at: datetime


class MediaListItem(BaseModel):
    """Summary item for media listing."""
    id: str
    filename: str
    media_type: str
    duration_seconds: float
    created_at: datetime


class MediaDetail(BaseModel):
    """Full media metadata with transcript and timestamps."""
    id: str
    user_id: str
    filename: str
    media_type: str
    duration_seconds: float
    transcript: str
    summary: str
    timestamps: list[TimestampEntry] = []
    file_size_bytes: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None
