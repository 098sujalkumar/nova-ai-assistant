from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    document_id: str
    filename: str
    pages: int
    chunks: int
    ocr_applied: bool = False
    message: str


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    pages: int
    chunks: int
    uploaded_at: str


class Citation(BaseModel):
    document_id: str
    filename: str
    page: int | None = None
    chunk_index: int
    content: str
    score: float | None = None


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    session_id: str | None = None
    document_ids: list[str] | None = None
    stream: bool = True


class ChatResponse(BaseModel):
    answer: str
    session_id: str
    citations: list[Citation]


class SessionInfo(BaseModel):
    session_id: str
    message_count: int
    created_at: str


class HealthResponse(BaseModel):
    status: str
    documents_count: int
    sessions_count: int
