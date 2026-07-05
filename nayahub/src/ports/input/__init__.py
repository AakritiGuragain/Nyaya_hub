from abc import ABC, abstractmethod
from datetime import datetime
from src.domain.models import DocumentComplianceStatus, ComplianceIncident, LegalApplication

class AnalyzeDocumentUseCase(ABC):
    """Driving port for processing, classifying, and auditing unstructured legal text."""
    
    @abstractmethod
    async def execute(self, raw_text: str) -> DocumentComplianceStatus:
        """Executes the 3-part statutory analysis pipeline."""
        pass

class TriageIncidentUseCase(ABC):
    """Driving port for parsing conversational disputes into incidents and drafting a Nivedan."""
    
    @abstractmethod
    async def execute(self, conversational_log: str, incident_date: datetime) -> ComplianceIncident:
        """Parses arguments, calculates remaining Hadh-myad, and pulls legal precedents."""
        pass

class DraftApplicationUseCase(ABC):
    """Driving port for writing pristine formal Nepalese court/police pleadings."""
    
    @abstractmethod
    async def execute(self, incident: ComplianceIncident) -> LegalApplication:
        """Generates ready-to-print formal legal application letters in native Unicode."""
        pass