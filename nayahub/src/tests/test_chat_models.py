from uuid import UUID
from src.domain.models.chat import ChatMessage, ChatResponse

def test_chat_message_roles():
    msg = ChatMessage(role="user", content="My employer fired me")
    assert msg.role == "user"
    assert msg.content == "My employer fired me"

def test_chat_response_gathering():
    resp = ChatResponse(
        session_id=UUID("12345678-1234-5678-1234-567812345678"),
        reply="When did this happen?",
        stage="gathering"
    )
    assert resp.stage == "gathering"
    assert resp.incident is None
    assert resp.pleading is None
