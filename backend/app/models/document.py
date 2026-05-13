"""Document models — PDF upload and metadata."""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class DocumentUploadResponse(BaseModel):
    """Returned after successful PDF upload and processing."""
    id: str
    filename: str
    page_count: int
    chunk_count: int
    summary: str
    created_at: datetime


class DocumentListItem(BaseModel):
    """Summary item for document listing."""
    id: str
    filename: str
    page_count: int
    created_at: datetime


class DocumentDetail(BaseModel):
    """Full document metadata."""
    id: str
    user_id: str
    filename: str
    page_count: int
    chunk_count: int
    summary: str
    text_preview: str = ""
    file_size_bytes: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None
