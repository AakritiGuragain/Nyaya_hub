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
async def test_execute_stream_normal_path_yields_tokens_then_done(chat_service):
    service, llm, _, storage, _ = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [
        ChatMessage(role="user", content="I was fired")
    ]

    async def fake_stream(*args, **kwargs):
        yield "When did"
        yield " this happen?"

    llm.generate_chat_stream = fake_stream

    events = []
    async for event in service.execute_stream(user_id=USER_ID, message="I was fired"):
        events.append(event)

    token_events = [e for e in events if e["type"] == "token"]
    done_events = [e for e in events if e["type"] == "done"]

    assert len(token_events) == 2
    assert token_events[0]["content"] == "When did"
    assert token_events[1]["content"] == " this happen?"
    assert len(done_events) == 1
    assert done_events[0]["stage"] == "gathering"
    assert done_events[0]["session_id"] == str(SESSION_ID)


@pytest.mark.asyncio
async def test_execute_stream_saves_assembled_reply_to_db(chat_service):
    service, llm, _, storage, _ = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [
        ChatMessage(role="user", content="I was fired")
    ]

    async def fake_stream(*args, **kwargs):
        yield "When did"
        yield " this happen?"

    llm.generate_chat_stream = fake_stream

    async for _ in service.execute_stream(user_id=USER_ID, message="I was fired"):
        pass

    storage.save_message.assert_called_with(SESSION_ID, "assistant", "When did this happen?")


@pytest.mark.asyncio
async def test_execute_stream_creates_new_session_when_none(chat_service):
    service, llm, _, storage, _ = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [ChatMessage(role="user", content="hi")]

    async def fake_stream(*args, **kwargs):
        yield "Hello"

    llm.generate_chat_stream = fake_stream

    async for _ in service.execute_stream(user_id=USER_ID, message="hi", session_id=None):
        pass

    storage.create_session.assert_called_once_with(USER_ID)


@pytest.mark.asyncio
async def test_execute_stream_triage_path(chat_service):
    service, llm, _, storage, triage = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [
        ChatMessage(role="user", content="Fired Jan 1 2025 by ABC Corp")
    ]
    storage.save_incident.return_value = INCIDENT_ID
    triage.execute.return_value = make_mock_incident()
    triage.generate_pleading.return_value = make_mock_pleading()

    async def fake_stream(*args, **kwargs):
        yield "[READY_TO_TRIAGE]\n"
        yield "I have all the details."

    llm.generate_chat_stream = fake_stream

    events = []
    async for event in service.execute_stream(user_id=USER_ID, message="Fired Jan 1 2025 by ABC Corp"):
        events.append(event)

    done = next(e for e in events if e["type"] == "done")
    assert done["stage"] == "drafted"
    assert "incident" in done
    assert "pleading" in done
    assert done["session_id"] == str(SESSION_ID)
    triage.execute.assert_called_once()
    triage.generate_pleading.assert_called_once()
    storage.update_session_stage.assert_called_once_with(SESSION_ID, "drafted")


@pytest.mark.asyncio
async def test_execute_stream_triage_strips_sentinel_from_saved_reply(chat_service):
    service, llm, _, storage, triage = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [ChatMessage(role="user", content="x")]
    storage.save_incident.return_value = INCIDENT_ID
    triage.execute.return_value = make_mock_incident()
    triage.generate_pleading.return_value = make_mock_pleading()

    async def fake_stream(*args, **kwargs):
        yield "[READY_TO_TRIAGE]\n"
        yield "Preparing your case."

    llm.generate_chat_stream = fake_stream

    async for _ in service.execute_stream(user_id=USER_ID, message="x"):
        pass

    saved_content = storage.save_message.call_args[0][2]
    assert "[READY_TO_TRIAGE]" not in saved_content
    assert "Preparing your case." in saved_content


@pytest.mark.asyncio
async def test_execute_stream_yields_error_event_on_exception(chat_service):
    service, llm, _, storage, _ = chat_service
    storage.create_session.return_value = SESSION_ID
    storage.get_session_history.return_value = [ChatMessage(role="user", content="hi")]

    async def fake_stream(*args, **kwargs):
        yield "partial"
        raise RuntimeError("Groq connection dropped")

    llm.generate_chat_stream = fake_stream

    events = []
    async for event in service.execute_stream(user_id=USER_ID, message="hi"):
        events.append(event)

    error_events = [e for e in events if e["type"] == "error"]
    assert len(error_events) == 1
    assert "Groq connection dropped" in error_events[0]["detail"]
