from typing import List, Optional
from pydantic import BaseModel, Field


class DocumentStatus(BaseModel):
    id: str
    filename: str
    status: str
    chunk_count: int = 0


class UploadResponse(BaseModel):
    documents: List[DocumentStatus]
    message: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None


class Citation(BaseModel):
    filename: str
    page_number: int


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    citations: List[Citation]


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: str


class Message(BaseModel):
    role: str
    content: str
    citations: List[Citation] = []


class ConversationDetail(BaseModel):
    id: str
    title: str
    created_at: str
    messages: List[Message]
