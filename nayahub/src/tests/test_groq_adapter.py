import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pydantic import BaseModel
from src.domain.models.chat import ChatMessage


class SimpleSchema(BaseModel):
    answer: str


@pytest.mark.asyncio
async def test_generate_structured_output_returns_parsed_model():
    with patch("src.adapters.output.groq_adapter.AsyncGroq") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client

        mock_response = MagicMock()
        mock_response.choices[0].message.content = '{"answer": "yes"}'
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        from src.adapters.output.groq_adapter import GroqAdapter
        adapter = GroqAdapter()

        result = await adapter.generate_structured_output(
            system_instruction="Reply in JSON.",
            user_content="Is this valid?",
            schema=SimpleSchema,
        )

        assert isinstance(result, SimpleSchema)
        assert result.answer == "yes"
        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        assert call_kwargs["response_format"] == {"type": "json_object"}
        assert call_kwargs["temperature"] == 0.1


@pytest.mark.asyncio
async def test_generate_chat_response_returns_string():
    with patch("src.adapters.output.groq_adapter.AsyncGroq") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client

        mock_response = MagicMock()
        mock_response.choices[0].message.content = "When did this happen?"
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        from src.adapters.output.groq_adapter import GroqAdapter
        adapter = GroqAdapter()

        history = [ChatMessage(role="user", content="My boss fired me")]
        result = await adapter.generate_chat_response(
            system_instruction="You are a Nepalese legal assistant.",
            history=history,
        )

        assert result == "When did this happen?"
        messages_sent = mock_client.chat.completions.create.call_args.kwargs["messages"]
        assert messages_sent[0] == {"role": "system", "content": "You are a Nepalese legal assistant."}
        assert messages_sent[1] == {"role": "user", "content": "My boss fired me"}


@pytest.mark.asyncio
async def test_generate_chat_response_raises_on_none_content():
    with patch("src.adapters.output.groq_adapter.AsyncGroq") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client

        mock_response = MagicMock()
        mock_response.choices[0].message.content = None
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        from src.adapters.output.groq_adapter import GroqAdapter
        adapter = GroqAdapter()

        with pytest.raises(ValueError, match="Groq returned no text"):
            await adapter.generate_chat_response("sys", [ChatMessage(role="user", content="hi")])


@pytest.mark.asyncio
async def test_generate_chat_stream_yields_text_chunks():
    with patch("src.adapters.output.groq_adapter.AsyncGroq") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client

        def make_chunk(text):
            chunk = MagicMock()
            chunk.choices[0].delta.content = text
            return chunk

        async def fake_stream():
            yield make_chunk("Under Nepal's")
            yield make_chunk(" Labour Act")
            yield make_chunk(None)  # None chunks must be filtered out

        mock_client.chat.completions.create = AsyncMock(return_value=fake_stream())

        from src.adapters.output.groq_adapter import GroqAdapter
        adapter = GroqAdapter()

        history = [ChatMessage(role="user", content="What are my rights?")]
        chunks = []
        async for chunk in adapter.generate_chat_stream("You are helpful.", history):
            chunks.append(chunk)

        assert chunks == ["Under Nepal's", " Labour Act"]


@pytest.mark.asyncio
async def test_generate_chat_stream_passes_system_and_history():
    with patch("src.adapters.output.groq_adapter.AsyncGroq") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client

        async def fake_stream():
            yield MagicMock(**{"choices": [MagicMock(**{"delta": MagicMock(content="hi")})]})

        mock_client.chat.completions.create = AsyncMock(return_value=fake_stream())

        from src.adapters.output.groq_adapter import GroqAdapter
        adapter = GroqAdapter()

        history = [
            ChatMessage(role="user", content="msg1"),
            ChatMessage(role="assistant", content="reply1"),
            ChatMessage(role="user", content="msg2"),
        ]
        async for _ in adapter.generate_chat_stream("sys", history):
            pass

        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        assert call_kwargs["stream"] is True
        messages = call_kwargs["messages"]
        assert messages[0] == {"role": "system", "content": "sys"}
        assert messages[1] == {"role": "user", "content": "msg1"}
        assert messages[2] == {"role": "assistant", "content": "reply1"}
        assert messages[3] == {"role": "user", "content": "msg2"}
