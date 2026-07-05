import pytest
import json
from uuid import UUID
from datetime import datetime, timezone
from src.adapters.output.postgres_storage_adapter import PostgresStorageAdapter
from src.domain.models.chat import ChatMessage
from src.domain.models.incident import ComplianceIncident, MatchedPrecedent
from src.domain.models.application import LegalApplication
from src.domain.models.document import DocumentComplianceStatus, ClassificationBlock, ExecutiveSummary, LegalAuditBlock
from src.domain.models.enums import DocumentType, UrgencyLevel

pytestmark = pytest.mark.integration

@pytest.fixture
async def storage(db_pool):
    return PostgresStorageAdapter(db_pool)

@pytest.fixture
async def test_user_id(db_pool):
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow(
            "INSERT INTO users (name) VALUES ($1) RETURNING id", "Test User"
        )
    yield row['id']
    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM users WHERE id = $1", row['id'])

@pytest.mark.asyncio
async def test_create_session_returns_uuid(storage, test_user_id):
    session_id = await storage.create_session(test_user_id)
    assert isinstance(session_id, UUID)

@pytest.mark.asyncio
async def test_save_and_retrieve_messages(storage, test_user_id):
    session_id = await storage.create_session(test_user_id)
    await storage.save_message(session_id, "user", "My employer fired me")
    await storage.save_message(session_id, "assistant", "When did this happen?")

    history = await storage.get_session_history(session_id)
    assert len(history) == 2
    assert history[0] == ChatMessage(role="user", content="My employer fired me")
    assert history[1] == ChatMessage(role="assistant", content="When did this happen?")

@pytest.mark.asyncio
async def test_get_session_history_limit_returns_last_n_in_chronological_order(storage, test_user_id):
    session_id = await storage.create_session(test_user_id)
    messages = [f"message {i}" for i in range(12)]
    roles = ["user", "assistant"] * 6
    for role, content in zip(roles, messages):
        await storage.save_message(session_id, role, content)

    history = await storage.get_session_history(session_id, limit=10)

    assert len(history) == 10
    assert history[0].content == "message 2"
    assert history[-1].content == "message 11"

@pytest.mark.asyncio
async def test_update_session_stage(storage, test_user_id):
    session_id = await storage.create_session(test_user_id)
    await storage.update_session_stage(session_id, "drafted")
    async with storage.pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT stage FROM chat_sessions WHERE id = $1", session_id
        )
    assert row['stage'] == "drafted"

@pytest.mark.asyncio
async def test_save_incident_returns_uuid(storage, test_user_id):
    session_id = await storage.create_session(test_user_id)
    incident = ComplianceIncident(
        unstructured_log="Test log",
        breached_rights=["Labor Act Section 142"],
        incident_date=datetime.now(timezone.utc),
        remaining_hadh_myad_days=45,
        urgency=UrgencyLevel.MEDIUM,
        matched_precedents=[]
    )
    incident_id = await storage.save_incident(session_id, incident)
    assert isinstance(incident_id, UUID)

@pytest.mark.asyncio
async def test_save_legal_application(storage, test_user_id):
    session_id = await storage.create_session(test_user_id)
    incident = ComplianceIncident(
        unstructured_log="Test",
        breached_rights=[],
        incident_date=datetime.now(timezone.utc),
        remaining_hadh_myad_days=30,
        urgency=UrgencyLevel.HIGH,
        matched_precedents=[]
    )
    incident_id = await storage.save_incident(session_id, incident)
    application = LegalApplication(
        target_authority="District Court",
        subject_heading="Subject",
        prayer_body="Body",
        remedy_demanded="Remedy",
        signatory_placeholder="Signature"
    )
    await storage.save_legal_application(incident_id, application)
    async with storage.pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT target_authority FROM legal_applications WHERE incident_id = $1",
            incident_id
        )
    assert row['target_authority'] == "District Court"

@pytest.mark.asyncio
async def test_save_document_audit(storage, test_user_id):
    from src.domain.models.document import DocumentComplianceStatus, ClassificationBlock, ExecutiveSummary, LegalAuditBlock
    from src.domain.models.enums import DocumentType
    audit = DocumentComplianceStatus(
        classification=ClassificationBlock(
            document_type=DocumentType.KARAR,
            legal_justification="Valid contract under Contract Act 2056"
        ),
        summary=ExecutiveSummary(
            primary_parties=["Party A", "Party B"],
            core_subject_matter="Land sale agreement",
            financial_parameters="NPR 500,000"
        ),
        audit=LegalAuditBlock(
            has_compound_interest=False,
            interest_exceeds_threshold=False,
            missing_execution_elements=[],
            remedial_advice="No action required"
        )
    )
    await storage.save_document_audit(test_user_id, "contract.txt", audit)
    async with storage.pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT filename FROM document_audits WHERE user_id = $1", test_user_id
        )
    assert row['filename'] == "contract.txt"
