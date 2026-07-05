from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from src.domain.models.chat import ChatMessage

@pytest.mark.asyncio
async def test_generate_chat_response_returns_string():
    with patch("src.adapters.output.gemini_adapter.genai.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        mock_response = MagicMock()
        mock_response.text = "Can you tell me when this happened?"
        mock_client.aio.models.generate_content = AsyncMock(return_value=mock_response)

        from src.adapters.output.gemini_adapter import GeminiAdapter
        adapter = GeminiAdapter()

        history = [ChatMessage(role="user", content="My boss fired me unfairly")]
        result = await adapter.generate_chat_response(
            system_instruction="You are a Nepalese legal assistant.",
            history=history
        )

        assert result == "Can you tell me when this happened?"
        assert isinstance(result, str)
