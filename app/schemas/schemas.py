from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid


class DocumentResponse(BaseModel):
    id: uuid.UUID
    name: str
    file_type: str
    upload_date: datetime
    chunk_count: int
    status: str
    file_size_bytes: Optional[int] = None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    total: int
    documents: List[DocumentResponse]


class UploadResponse(BaseModel):
    message: str
    document_id: uuid.UUID
    document_name: str
    chunks_created: int
    status: str


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)


class SourceChunk(BaseModel):
    document_name: str
    chunk_preview: str
    relevance_score: float
    chunk_index: int


class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]
    confidence: str
    tokens_used: Optional[int] = None
    had_relevant_results: bool = True


class QueryLogResponse(BaseModel):
    id: uuid.UUID
    question: str
    answer: str
    timestamp: datetime
    document_names_used: Optional[List[str]] = None
    chunks_retrieved: int
    tokens_consumed: Optional[int] = None
    confidence_level: Optional[str] = None
    had_relevant_results: int

    class Config:
        from_attributes = True


class QueryLogListResponse(BaseModel):
    total: int
    logs: List[QueryLogResponse]
