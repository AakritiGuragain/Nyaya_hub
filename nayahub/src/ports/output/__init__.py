from abc import ABC, abstractmethod
from typing import AsyncGenerator, List, Optional, Type, TypeVar
from pydantic import BaseModel
from src.domain.models import MatchedPrecedent, StatuteChunk
from src.domain.models.chat import ChatMessage
from src.ports.output.storage_port import StoragePort

T = TypeVar('T', bound=BaseModel)


class LLMPort(ABC):

    @abstractmethod
    async def generate_structured_output(
        self,
        system_instruction: str,
        user_content: str,
        schema: Type[T]
    ) -> T:
        pass

    @abstractmethod
    async def generate_chat_response(
        self,
        system_instruction: str,
        history: List[ChatMessage]
    ) -> str:
        pass

    @abstractmethod
    async def generate_chat_stream(
        self,
        system_instruction: str,
        history: List[ChatMessage]
    ) -> AsyncGenerator[str, None]:
        raise NotImplementedError


class VectorDatabasePort(ABC):

    @abstractmethod
    async def generate_embedding(self, text: str) -> List[float]:
        pass

    @abstractmethod
    async def query_landmark_precedents(
        self,
        query_embedding: List[float],
        limit: int = 3
    ) -> List[MatchedPrecedent]:
        pass

    @abstractmethod
    async def query_statutes(
        self,
        query_embedding: List[float],
        limit: int = 3
    ) -> List[StatuteChunk]:
        pass

    @abstractmethod
    async def insert_statute_chunks(
        self,
        chunks: List[StatuteChunk]
    ) -> None:
        pass


__all__ = ["LLMPort", "VectorDatabasePort", "StoragePort"]
