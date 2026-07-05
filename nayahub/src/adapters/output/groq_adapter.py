from groq import AsyncGroq
from pydantic import BaseModel
from typing import List, Type, TypeVar

from src.ports.output import LLMPort
from src.core.config import settings
from src.domain.models.chat import ChatMessage

T = TypeVar('T', bound=BaseModel)


class GroqAdapter(LLMPort):

    def __init__(self, model_id: str = "llama-3.3-70b-versatile"):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set")
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.model_id = model_id

    async def generate_structured_output(
        self,
        system_instruction: str,
        user_content: str,
        schema: Type[T]
    ) -> T:
        response = await self.client.chat.completions.create(
            model=self.model_id,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_content},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        raw = response.choices[0].message.content
        if raw is None:
            raise ValueError("Groq returned no content for structured output — response may have been blocked")
        return schema.model_validate_json(raw)

    async def generate_chat_response(
        self,
        system_instruction: str,
        history: List[ChatMessage]
    ) -> str:
        messages = [{"role": "system", "content": system_instruction}]
        messages += [
            {"role": msg.role, "content": msg.content}
            for msg in history
        ]
        response = await self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            temperature=0.7,
        )
        content = response.choices[0].message.content
        if content is None:
            raise ValueError("Groq returned no text — response may have been blocked")
        return content

    async def generate_chat_stream(
        self,
        system_instruction: str,
        history: List[ChatMessage]
    ):
        messages = [{"role": "system", "content": system_instruction}]
        messages += [
            {"role": msg.role, "content": msg.content}
            for msg in history
        ]
        stream = await self.client.chat.completions.create(
            model=self.model_id,
            messages=messages,
            temperature=0.7,
            stream=True,
        )
        async for chunk in stream:
            content = chunk.choices[0].delta.content
            if content:
                yield content
