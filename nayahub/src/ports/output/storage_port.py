from abc import ABC, abstractmethod
from typing import List, Literal, Optional
from uuid import UUID
from src.domain.models.chat import ChatMessage
from src.domain.models.incident import ComplianceIncident
from src.domain.models.application import LegalApplication
from src.domain.models.document import DocumentComplianceStatus

class StoragePort(ABC):

    @abstractmethod
    async def create_session(self, user_id: UUID) -> UUID:
        pass

    @abstractmethod
    async def save_message(self, session_id: UUID, role: Literal["user", "assistant"], content: str) -> None:
        pass

    @abstractmethod
    async def get_session_history(self, session_id: UUID, limit: Optional[int] = None) -> List[ChatMessage]:
        pass

    @abstractmethod
    async def update_session_stage(self, session_id: UUID, stage: Literal["gathering", "drafted"]) -> None:
        pass

    @abstractmethod
    async def save_incident(self, session_id: UUID, incident: ComplianceIncident) -> UUID:
        pass

    @abstractmethod
    async def save_legal_application(self, incident_id: UUID, application: LegalApplication) -> None:
        pass

    @abstractmethod
    async def save_document_audit(
        self,
        user_id: Optional[UUID],
        filename: str,
        result: DocumentComplianceStatus
    ) -> None:
        pass

    @abstractmethod
    async def create_user(self, name: str, email: str, password_hash: str, role: str) -> dict:
        pass

    @abstractmethod
    async def get_user_by_email(self, email: str) -> Optional[dict]:
        pass

    @abstractmethod
    async def upsert_google_user(
        self, google_id: str, email: str, name: str, avatar_url: Optional[str]
    ) -> dict:
        pass

    @abstractmethod
    async def get_session_owner(self, session_id: UUID) -> Optional[UUID]:
        pass

    @abstractmethod
    async def get_session_summary(self, session_id: UUID) -> Optional[dict]:
        pass

    @abstractmethod
    async def get_user_sessions(self, user_id: UUID, limit: int = 30) -> list[dict]:
        pass
