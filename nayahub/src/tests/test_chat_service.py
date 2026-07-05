import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID
from datetime import datetime, timezone

from src.application.services.chat_service import ChatService
from src.ports.output import LLMPort, VectorDatabasePort
from src.ports.output.storage_port import StoragePort
from src.application.services.incident_triage import IncidentTriageService
from src.domain.models.chat import ChatMessage
from src.domain.models.incident import ComplianceIncident, MatchedPrecedent
from src.domain.models.application import LegalApplication
from src.domain.models.enums import UrgencyLevel

SESSION_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
USER_ID = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
INCIDENT_ID = UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")

def make_mock_incident():
    return ComplianceIncident(
        unstructured_log="fired without notice",
        breached_rights=["Labor Act Section 142"],
        incident_date=datetime.now(timezone.utc),
        remaining_hadh_myad_days=45,
        urgency=UrgencyLevel.MEDIUM,
        matched_precedents=[]
    )

def make_mock_pleading():
    return LegalApplication(
        target_authority="District Labour Office",
        subject_heading="Subject",
        prayer_body="Body",
        remedy_demanded="Reinstatement",
        signatory_placeholder="Signature"
    )

@pytest.fixture
def chat_service():
    llm = AsyncMock(spec=LLMPort)
    vector_db = AsyncMock(spec=VectorDatabasePort)
    storage = AsyncMock(spec=StoragePort)
    triage = AsyncMock(spec=IncidentTriageService)
    return ChatService(
        llm_port=llm,
        vector_db_port=vector_db,
        storage_port=storage,
        triage_service=triage
    ), llm, vector_db, storage, triage

@pytest.mark.asyncio
async def test_new_session_created_when_no_session_id(chat_service):
    service, llm, _, storage, _ = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [
        ChatMessage(role="user", content="I was fired")
    ]
    llm.generate_chat_response.return_value = "When did this happen?"

    result = await service.execute(user_id=USER_ID, message="I was fired", session_id=None)

    storage.create_session.assert_called_once_with(USER_ID)
    assert result.session_id == SESSION_ID

@pytest.mark.asyncio
async def test_gathering_stage_returns_reply(chat_service):
    service, llm, _, storage, _ = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [
        ChatMessage(role="user", content="My employer fired me")
    ]
    llm.generate_chat_response.return_value = "Can you tell me when this happened?"

    result = await service.execute(user_id=USER_ID, message="My employer fired me")

    assert result.stage == "gathering"
    assert result.reply == "Can you tell me when this happened?"
    assert result.incident is None
    assert result.pleading is None

@pytest.mark.asyncio
async def test_ready_to_triage_triggers_full_pipeline(chat_service):
    service, llm, _, storage, triage = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [
        ChatMessage(role="user", content="Fired without notice on Jan 1 2025 by ABC Company")
    ]
    llm.generate_chat_response.return_value = (
        "[READY_TO_TRIAGE]\nI have everything I need. Preparing your case now."
    )
    triage.execute.return_value = make_mock_incident()
    storage.save_incident.return_value = INCIDENT_ID
    triage.generate_pleading.return_value = make_mock_pleading()

    result = await service.execute(user_id=USER_ID, message="Fired without notice on Jan 1 2025 by ABC Company")

    assert result.stage == "drafted"
    assert "[READY_TO_TRIAGE]" not in result.reply
    assert result.incident is not None
    assert result.pleading is not None
    triage.execute.assert_called_once()
    storage.save_incident.assert_called_once()
    triage.generate_pleading.assert_called_once()
    storage.save_legal_application.assert_called_once()
    storage.update_session_stage.assert_called_once_with(SESSION_ID, "drafted")

@pytest.mark.asyncio
async def test_chat_service_fetches_last_10_messages_as_history(chat_service):
    service, llm, _, storage, _ = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [
        ChatMessage(role="user", content="I was fired")
    ]
    llm.generate_chat_response.return_value = "When did this happen?"

    await service.execute(user_id=USER_ID, message="I was fired", session_id=SESSION_ID)

    storage.get_session_history.assert_called_once_with(SESSION_ID, limit=10)

@pytest.mark.asyncio
async def test_llm_receives_history_returned_by_storage(chat_service):
    service, llm, _, storage, _ = chat_service
    history = [
        ChatMessage(role="user", content="msg1"),
        ChatMessage(role="assistant", content="reply1"),
        ChatMessage(role="user", content="msg2"),
    ]
    storage.get_session_history.return_value = history
    llm.generate_chat_response.return_value = "next reply"

    await service.execute(user_id=USER_ID, message="msg2", session_id=SESSION_ID)

    llm.generate_chat_response.assert_called_once()
    _, kwargs = llm.generate_chat_response.call_args
    assert kwargs["history"] == history
