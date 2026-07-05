from uuid import UUID
from typing import Literal, Optional
from pydantic import BaseModel
from src.domain.models.incident import ComplianceIncident
from src.domain.models.application import LegalApplication

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str

class ChatResponse(BaseModel):
    session_id: UUID
    reply: str
    stage: Literal["gathering", "drafted"]
    incident: Optional[ComplianceIncident] = None
    pleading: Optional[LegalApplication] = None
