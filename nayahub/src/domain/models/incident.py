# src/domain/models/incident.py
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import List, Optional
from src.domain.models.enums import UrgencyLevel
from src.domain.models.statute import StatuteChunk

class ExtractedRights(BaseModel):
    breached_rights: List[str] = Field(..., description="Statutory violations mapped under current codifications.")
    incident_days_ago: int = Field(
        default=0,
        description="How many days ago the incident occurred. 0=today, 1=yesterday, 7=last week, 30=last month. Extract from the user's words."
    )
    statutory_limit_days: int = Field(
        default=90,
        description="The applicable Hadh-Myad filing deadline in days under Nepalese law for this type of case. Labour disputes: 35. Contract breaches: 90. Civil tort: 35. Property: 365."
    )

    @field_validator("breached_rights", mode="before")
    @classmethod
    def flatten_to_strings(cls, v):
        result = []
        for item in v:
            if isinstance(item, str):
                result.append(item)
            elif isinstance(item, dict):
                result.append(next(iter(item.values()), ""))
        return result


class MatchedPrecedent(BaseModel):
    nkp_index: str = Field(..., description="Official Nepal Kanoon Patrika landmark index identification string.")
    judicial_doctrine: str = Field(..., description="The underlying 'Pratipadit Siddhanta' issued by the Supreme Court.")
    actionable_recommendation: str = Field(..., description="Tactical legal step optimized for client based on historical outcome.")
    statute_source: Optional[str] = Field(None, description="The primary Nepalese statute or act this precedent interprets.")

class ComplianceIncident(BaseModel):
    unstructured_log: str
    breached_rights: List[str] = Field(..., description="Statutory violations mapped under current codifications.")
    incident_date: datetime
    remaining_hadh_myad_days: int
    urgency: UrgencyLevel
    matched_precedents: List[MatchedPrecedent] = Field(default_factory=list)
    matched_statutes: List[StatuteChunk] = Field(default_factory=list)