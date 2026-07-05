from src.adapters.input.http_routes import router

_REGISTERED_PATHS = {route.path for route in router.routes}


def test_triage_incident_endpoint_is_removed():
    assert "/api/v1/legal/triage-incident" not in _REGISTERED_PATHS


def test_draft_pleading_endpoint_is_removed():
    assert "/api/v1/legal/draft-pleading" not in _REGISTERED_PATHS


def test_chat_endpoint_exists():
    assert "/api/v1/legal/chat" in _REGISTERED_PATHS


def test_analyze_document_endpoint_exists():
    assert "/api/v1/legal/analyze-document" in _REGISTERED_PATHS

def test_chat_history_endpoint_exists():
    assert "/api/v1/legal/chat/{session_id}/history" in _REGISTERED_PATHS


def test_chat_stream_endpoint_exists():
    assert "/api/v1/legal/chat/stream" in _REGISTERED_PATHS
