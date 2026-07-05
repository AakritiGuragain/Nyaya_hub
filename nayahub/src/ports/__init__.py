from abc import ABC, abstractmethod
from typing import Type, TypeVar, List
from pydantic import BaseModel
from src.domain.models import MatchedPrecedent

T = TypeVar('T', bound=BaseModel)

class LLMPort(ABC):
    """Outbound port for strict structured legal reasoning and drafting via LLMs."""
    
    @abstractmethod
    async def generate_structured_output(self, system_instruction: str, user_content: str, schema: Type[T]) -> T:
        """Forces the LLM to return data perfectly conforming to a domain Pydantic model."""
        pass

class VectorDatabasePort(ABC):
    """Outbound port for semantic retrieval against legal encodings."""
    
    @abstractmethod
    async def query_landmark_precedents(self, query_embedding: List[float], limit: int = 3) -> List[MatchedPrecedent]:
        """Queries pgvector database for historical Nepal Kanoon Patrika (NKP) rulings."""
        pass

    @abstractmethod
    async def generate_embedding(self, text: str) -> List[float]:
        """Converts raw Nepalese legal text chunks into mathematical vector representations."""
        pass

class PrecedentScraperPort(ABC):
    """Outbound port for live dynamic fetching from online judicial databases."""
    
    @abstractmethod
    async def fetch_supreme_court_text(self, url: str) -> str:
        """Crawls target NKP indices or web structures to pull raw ruling text blocks."""
        pass