"""Message schemas."""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional
import uuid


class MessageResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    visit_id: Optional[uuid.UUID] = None
    direction: str
    content: str
    message_type: str
    sentiment: Optional[str] = None
    severity: Optional[str] = None
    is_read: bool
    scheduled_for: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ReplyRequest(BaseModel):
    """Patient submits a reply via their care page."""
    content: str


class ChatRequest(BaseModel):
    """Staff asks the agent a question."""
    question: str
    patient_id: Optional[str] = None   # narrow context to one patient if provided


class ChatResponse(BaseModel):
    answer: str
    sources: Optional[list] = None
