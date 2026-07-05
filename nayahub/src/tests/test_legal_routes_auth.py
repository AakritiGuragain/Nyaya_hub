from uuid import uuid4
from unittest.mock import AsyncMock

from src.main import app
from src.adapters.input.http_routes import get_storage_adapter, get_chat_service
from src.core.security import create_access_token
from src.domain.models.chat import ChatResponse, ChatMessage


CITIZEN_ID = uuid4()
LAWYER_ID = uuid4()
SESSION_ID = uuid4()

citizen_token = lambda: create_access_token(CITIZEN_ID, "citizen", "Citizen", "c@c.com")
lawyer_token = lambda: create_access_token(LAWYER_ID, "lawyer", "Lawyer", "l@l.com")


def test_chat_requires_auth(app_client):
    resp = app_client.post("/api/v1/legal/chat", json={"message": "help"})
    assert resp.status_code in (401, 403)


def test_chat_with_valid_token(app_client):
    mock_service = AsyncMock()
    mock_service.execute.return_value = ChatResponse(
        session_id=SESSION_ID, reply="Hello", stage="gathering"
    )
    app.dependency_overrides[get_chat_service] = lambda: mock_service
    resp = app_client.post(
        "/api/v1/legal/chat",
        json={"message": "I need help"},
        headers={"Authorization": f"Bearer {citizen_token()}"},
    )
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert resp.json()["reply"] == "Hello"


def test_history_requires_auth(app_client):
    resp = app_client.get(f"/api/v1/legal/chat/{SESSION_ID}/history")
    assert resp.status_code in (401, 403)


def test_history_citizen_own_session(app_client):
    mock_storage = AsyncMock()
    mock_storage.get_session_owner.return_value = CITIZEN_ID
    mock_storage.get_session_history.return_value = [ChatMessage(role="user", content="hi")]
    app.dependency_overrides[get_storage_adapter] = lambda: mock_storage
    resp = app_client.get(
        f"/api/v1/legal/chat/{SESSION_ID}/history",
        headers={"Authorization": f"Bearer {citizen_token()}"},
    )
    app.dependency_overrides.clear()
    assert resp.status_code == 200


def test_history_citizen_other_session_returns_403(app_client):
    mock_storage = AsyncMock()
    mock_storage.get_session_owner.return_value = uuid4()  # different user
    app.dependency_overrides[get_storage_adapter] = lambda: mock_storage
    resp = app_client.get(
        f"/api/v1/legal/chat/{SESSION_ID}/history",
        headers={"Authorization": f"Bearer {citizen_token()}"},
    )
    app.dependency_overrides.clear()
    assert resp.status_code == 403


def test_history_lawyer_any_session(app_client):
    mock_storage = AsyncMock()
    mock_storage.get_session_owner.return_value = CITIZEN_ID
    mock_storage.get_session_history.return_value = []
    app.dependency_overrides[get_storage_adapter] = lambda: mock_storage
    resp = app_client.get(
        f"/api/v1/legal/chat/{SESSION_ID}/history",
        headers={"Authorization": f"Bearer {lawyer_token()}"},
    )
    app.dependency_overrides.clear()
    assert resp.status_code == 200


def test_summary_requires_lawyer_role(app_client):
    mock_storage = AsyncMock()
    app.dependency_overrides[get_storage_adapter] = lambda: mock_storage
    resp = app_client.get(
        f"/api/v1/legal/chat/{SESSION_ID}/summary",
        headers={"Authorization": f"Bearer {citizen_token()}"},
    )
    app.dependency_overrides.clear()
    assert resp.status_code == 403


def test_summary_returns_session_data_for_lawyer(app_client):
    mock_storage = AsyncMock()
    mock_storage.get_session_summary.return_value = {
        "session_id": SESSION_ID,
        "reply": "",
        "stage": "drafted",
        "incident": {
            "unstructured_log": "test",
            "breached_rights": ["Right to fair trial"],
            "incident_date": "2026-01-01T00:00:00+00:00",
            "remaining_hadh_myad_days": 10,
            "urgency": "Medium",
            "matched_precedents": [],
        },
        "pleading": {
            "target_authority": "District Court",
            "subject_heading": "Subject",
            "prayer_body": "Body",
            "remedy_demanded": "Remedy",
            "signatory_placeholder": "Signature",
        },
    }
    app.dependency_overrides[get_storage_adapter] = lambda: mock_storage
    resp = app_client.get(
        f"/api/v1/legal/chat/{SESSION_ID}/summary",
        headers={"Authorization": f"Bearer {lawyer_token()}"},
    )
    app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert resp.json()["stage"] == "drafted"


def test_summary_404_when_session_missing(app_client):
    mock_storage = AsyncMock()
    mock_storage.get_session_summary.return_value = None
    app.dependency_overrides[get_storage_adapter] = lambda: mock_storage
    resp = app_client.get(
        f"/api/v1/legal/chat/{SESSION_ID}/summary",
        headers={"Authorization": f"Bearer {lawyer_token()}"},
    )
    app.dependency_overrides.clear()
    assert resp.status_code == 404
