# src/domain/models/__init__.py

from .document import (
    DocumentComplianceStatus, ClassificationBlock, ExecutiveSummary, LegalAuditBlock,
    ValidityBlock, KeyDataBlock, PlainLanguageBlock, RedFlag, RemediationBlock,
)
from .incident import ComplianceIncident, MatchedPrecedent
from .application import LegalApplication
from .chat import ChatMessage, ChatResponse
from .precedent import RawCase, NKPExtraction
from .statute import StatuteChunk
from .enums import *

__all__ = [
    "DocumentComplianceStatus",
    "ClassificationBlock",
    "ValidityBlock",
    "ExecutiveSummary",
    "KeyDataBlock",
    "LegalAuditBlock",
    "PlainLanguageBlock",
    "RedFlag",
    "RemediationBlock",
    "ComplianceIncident",
    "MatchedPrecedent",
    "LegalApplication",
    "ChatMessage",
    "ChatResponse",
    "RawCase",
    "NKPExtraction",
    "StatuteChunk",
]
