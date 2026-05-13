"""Chat models — sessions, messages, and Q&A payloads."""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class ChatMessage(BaseModel):
    """A single message in a chat session."""
    role: str  # "user" or "assistant"
    content: str
    sources: list[dict] = []
    timestamp_refs: list[dict] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    """User's question sent to the chatbot."""
    question: str = Field(..., min_length=1, max_length=5000)
    session_id: Optional[str] = None
    document_ids: list[str] = []
    media_ids: list[str] = []


class ChatResponse(BaseModel):
    """Non-streaming chat response."""
    session_id: str
    answer: str
    sources: list[dict] = []
    timestamp_refs: list[dict] = []


class ChatSessionItem(BaseModel):
    """Summary item for chat session listing."""
    id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class SummarizeRequest(BaseModel):
    """Request to summarize specific documents or media."""
    document_ids: list[str] = []
    media_ids: list[str] = []


class SummarizeResponse(BaseModel):
    """Summary result."""
    summary: str
    sources: list[dict] = []
