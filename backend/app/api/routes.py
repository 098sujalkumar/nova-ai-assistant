from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    DocumentInfo,
    HealthResponse,
    SessionInfo,
    UploadResponse,
)
from app.services.document_processor import list_documents, process_pdf
from app.services.memory import memory_store
from app.services.rag_chain import rag_service
from app.services.vector_store import vector_store

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        documents_count=vector_store.documents_count(),
        sessions_count=memory_store.count_sessions(),
    )


@router.post("/documents/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    try:
        result = process_pdf(content, file.filename)
        vector_store.add_documents(result["chunks_data"])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {exc}") from exc

    return UploadResponse(
        document_id=result["document_id"],
        filename=result["filename"],
        pages=result["pages"],
        chunks=result["chunks"],
        ocr_applied=result["ocr_applied"],
        message="Document uploaded and indexed successfully",
    )


@router.get("/documents", response_model=list[DocumentInfo])
async def get_documents():
    return [DocumentInfo(**doc) for doc in list_documents()]


@router.delete("/documents/{document_id}")
async def remove_document(document_id: str):
    deleted = vector_store.delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Document deleted", "document_id": document_id}


@router.post("/chat")
async def chat(request: ChatRequest):
    if request.stream:
        return StreamingResponse(
            rag_service.ask_stream(
                question=request.question,
                session_id=request.session_id,
                document_ids=request.document_ids,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    answer, session_id, citations = await rag_service.ask(
        question=request.question,
        session_id=request.session_id,
        document_ids=request.document_ids,
    )
    return ChatResponse(answer=answer, session_id=session_id, citations=citations)


@router.post("/sessions", response_model=SessionInfo)
async def create_session():
    session_id = memory_store.create_session()
    meta = next(s for s in memory_store.list_sessions() if s["session_id"] == session_id)
    return SessionInfo(**meta)


@router.get("/sessions", response_model=list[SessionInfo])
async def get_sessions():
    return [SessionInfo(**s) for s in memory_store.list_sessions()]
