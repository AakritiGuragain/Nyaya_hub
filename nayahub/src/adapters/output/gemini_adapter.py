# src/adapters/output/gemini_adapter.py
from google import genai
from google.genai import types
from pydantic import BaseModel
from typing import AsyncGenerator, Type, TypeVar, List
import json

from src.ports.output import LLMPort
from src.core.config import settings
from src.domain.models.chat import ChatMessage

T = TypeVar('T', bound=BaseModel)

class GeminiAdapter(LLMPort):
    """Concrete adapter connecting NyayaHub to Google's Gemini GenAI service layer."""

    def __init__(self, model_id: str = 'gemini-2.5-flash'):
        """Initializes client configurations using structural global settings keys."""
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self.model_id = model_id

    async def generate_structured_output(
        self,
        system_instruction: str,
        user_content: str,
        schema: Type[T]
    ) -> T:
        """Forces Gemini to emit clean JSON matching the target domain schema."""
        response = await self.client.aio.models.generate_content(
            model=self.model_id,
            contents=user_content,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.1,
            )
        )
        return schema.model_validate_json(response.text)

    async def generate_chat_response(
        self,
        system_instruction: str,
        history: List[ChatMessage]
    ) -> str:
        """Passes a full conversation history to Gemini and returns a plain-text response."""
        if history and history[-1].role == "assistant":
            raise ValueError("Chat history must end with a user message")
        contents = [
            types.Content(
                role="model" if msg.role == "assistant" else "user",
                parts=[types.Part(text=msg.content)]
            )
            for msg in history
        ]
        response = await self.client.aio.models.generate_content(
            model=self.model_id,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.7,
            )
        )
        if response.text is None:
            raise ValueError("Gemini returned no text — response may have been blocked by safety filters")
        return response.text

    async def generate_chat_stream(
        self,
        system_instruction: str,
        history: List[ChatMessage]
    ) -> AsyncGenerator[str, None]:
        raise NotImplementedError("GeminiAdapter does not support streaming; use GroqAdapter")