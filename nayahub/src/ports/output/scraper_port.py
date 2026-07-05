from abc import ABC, abstractmethod
from typing import List

from src.domain.models.precedent import RawCase


class PrecedentScraperPort(ABC):

    @abstractmethod
    def fetch_cases(self, limit: int) -> List[RawCase]:
        pass
