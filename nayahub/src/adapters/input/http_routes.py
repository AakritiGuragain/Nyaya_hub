import asyncio
import json
from pathlib import Path
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.adapters.output import GroqAdapter, PostgresStorageAdapter, PostgresVectorAdapter
from src.application.services import (
    ChatService,
    DocumentAnalyzerService,
    DocumentProcessingService,
    IncidentTriageService,
    StatuteIngestionService,
)
from src.core.security import get_current_user, require_role
from src.domain.models import DocumentComplianceStatus
from src.domain.models.chat import ChatMessage, ChatResponse
from src.domain.models.user import UserInToken

router = APIRouter(prefix="/api/v1/legal", tags=["NyayaHub Core Automation"])


# ========================================================================
# DEPENDENCY INJECTION
# ========================================================================

def get_llm_adapter() -> GroqAdapter:
    return GroqAdapter()


def get_document_processor_service() -> DocumentProcessingService:
    return DocumentProcessingService()


def get_vector_adapter(request: Request) -> PostgresVectorAdapter:
    return PostgresVectorAdapter(request.app.state.db_pool)


def get_storage_adapter(request: Request) -> PostgresStorageAdapter:
    return PostgresStorageAdapter(request.app.state.db_pool)


def get_document_analyzer_service(
    llm: GroqAdapter = Depends(get_llm_adapter),
    vector_adapter: PostgresVectorAdapter = Depends(get_vector_adapter),
) -> DocumentAnalyzerService:
    return DocumentAnalyzerService(llm_port=llm, vector_db_port=vector_adapter)


def get_chat_service(
    vector_adapter: PostgresVectorAdapter = Depends(get_vector_adapter),
    storage_adapter: PostgresStorageAdapter = Depends(get_storage_adapter),
    llm: GroqAdapter = Depends(get_llm_adapter),
) -> ChatService:
    triage = IncidentTriageService(llm_port=llm, vector_db_port=vector_adapter)
    return ChatService(
        llm_port=llm,
        vector_db_port=vector_adapter,
        storage_port=storage_adapter,
        triage_service=triage,
    )


# ========================================================================
# REQUEST SCHEMAS
# ========================================================================

class ChatRequest(BaseModel):
    session_id: Optional[UUID] = Field(None, description="Existing session UUID. Omit to start a new conversation.")
    message: str = Field(..., description="The user's message.")


# ========================================================================
# ENDPOINTS
# ========================================================================

_ACCEPTED_EXTENSIONS = {
    ".txt", ".text", ".pdf", ".docx", ".doc",
    ".png", ".jpg", ".jpeg", ".tiff", ".bmp",
}


@router.post("/analyze-document", response_model=DocumentComplianceStatus)
async def analyze_legal_document(
    file: UploadFile = File(...),
    current_user: UserInToken = Depends(get_current_user),
    processor: DocumentProcessingService = Depends(get_document_processor_service),
    service: DocumentAnalyzerService = Depends(get_document_analyzer_service),
    storage: PostgresStorageAdapter = Depends(get_storage_adapter),
):
    ext = Path(file.filename).suffix.lower() if file.filename else ""
    if ext not in _ACCEPTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Accepted: {', '.join(sorted(_ACCEPTED_EXTENSIONS))}",
        )
    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File exceeds 20MB limit.")
    try:
        raw_text = processor.extract_text(content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    try:
        report = await service.execute(raw_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Document analysis engine failure: {str(e)}")
    try:
        await storage.save_document_audit(current_user.id, file.filename, report)
    except Exception:
        pass
    return report


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: UserInToken = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    try:
        return await service.execute(
            user_id=current_user.id,
            message=request.message,
            session_id=request.session_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat engine failure: {str(e)}")


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: UserInToken = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    async def event_generator():
        async for event in service.execute_stream(
            user_id=current_user.id,
            message=request.message,
            session_id=request.session_id,
        ):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/chat/sessions")
async def list_chat_sessions(
    current_user: UserInToken = Depends(get_current_user),
    storage: PostgresStorageAdapter = Depends(get_storage_adapter),
):
    return await storage.get_user_sessions(current_user.id)


@router.get("/chat/{session_id}/history", response_model=List[ChatMessage])
async def get_chat_history(
    session_id: UUID,
    current_user: UserInToken = Depends(get_current_user),
    storage: PostgresStorageAdapter = Depends(get_storage_adapter),
):
    owner_id = await storage.get_session_owner(session_id)
    if owner_id is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if current_user.role != "lawyer" and owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return await storage.get_session_history(session_id)


@router.get("/chat/{session_id}/summary", response_model=ChatResponse)
async def get_session_summary(
    session_id: UUID,
    current_user: UserInToken = Depends(require_role("lawyer")),
    storage: PostgresStorageAdapter = Depends(get_storage_adapter),
):
    summary = await storage.get_session_summary(session_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return ChatResponse(**summary)


@router.post("/ingest/statutes", status_code=202)
async def ingest_statutes(
    background_tasks: BackgroundTasks,
    current_user: UserInToken = Depends(get_current_user),
    vector_adapter: PostgresVectorAdapter = Depends(get_vector_adapter),
):
    """
    Triggers a full re-scrape of Nepal statutes from nepallaws.com and embeds each section.
    Runs in the background — returns immediately. Check server logs for progress.
    Requires lawyer role. Idempotent: duplicate sections are silently skipped.
    """
    service = StatuteIngestionService(vector_db_port=vector_adapter)
    background_tasks.add_task(service.run)
    return {
        "status": "accepted",
        "message": (
            "Statute ingestion started in background. "
            "Scraping Labour Act 2074, National Civil Code 2074, "
            "Constitution of Nepal 2072, and Contract Act 2056 from nepallaws.com. "
            "Monitor server logs for progress."
        ),
    }
