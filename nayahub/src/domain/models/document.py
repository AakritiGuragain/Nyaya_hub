# src/domain/models/document.py
from pydantic import BaseModel, Field, field_validator
from typing import Any, List, Optional


def _coerce_to_str(v: Any) -> Any:
    if isinstance(v, dict):
        return "; ".join(f"{k}: {val}" for k, val in v.items())
    if isinstance(v, list):
        return "; ".join(str(i) for i in v)
    return v


class ClassificationBlock(BaseModel):
    document_family: Optional[str] = None
    legal_form: Optional[str] = None
    specific_document_type: Optional[str] = None
    legal_characterization: Optional[str] = None
    legal_justification: Optional[str] = None

    @field_validator("document_family", "legal_form", "specific_document_type",
                     "legal_characterization", "legal_justification", mode="before")
    @classmethod
    def flatten_str_fields(cls, v: Any) -> Any:
        return _coerce_to_str(v)


class ValidityBlock(BaseModel):
    enforceability_status: Optional[str] = None
    validity_reasoning: Optional[str] = None


class ExecutiveSummary(BaseModel):
    primary_parties: List[str] = Field(default_factory=list)
    core_subject_matter: Optional[str] = None
    key_obligations: Optional[str] = None
    financial_parameters: Optional[str] = None
    important_dates: Optional[str] = None
    overall_legal_effect: Optional[str] = None

    @field_validator("core_subject_matter", "key_obligations", "financial_parameters",
                     "important_dates", "overall_legal_effect", mode="before")
    @classmethod
    def flatten_str_fields(cls, v: Any) -> Any:
        return _coerce_to_str(v)


class KeyDataBlock(BaseModel):
    execution_date: Optional[str] = None
    signatures_present: bool = False
    thumbprints_present: bool = False
    witnesses: List[str] = Field(default_factory=list)
    guarantors: List[str] = Field(default_factory=list)
    monetary_amounts: List[str] = Field(default_factory=list)
    property_details: Optional[str] = None


class LegalAuditBlock(BaseModel):
    has_compound_interest: bool = False
    interest_exceeds_threshold: bool = False
    missing_execution_elements: List[str] = Field(default_factory=list)
    compliance_issues: List[str] = Field(default_factory=list)
    remedial_advice: Optional[str] = None

    @field_validator("remedial_advice", mode="before")
    @classmethod
    def flatten_str_fields(cls, v: Any) -> Any:
        return _coerce_to_str(v)


class PlainLanguageBlock(BaseModel):
    overall_recommendation: Optional[str] = None
    recommendation_reasoning: Optional[str] = None


class RedFlag(BaseModel):
    severity: str
    description: str
    consequence: Optional[str] = None
    corrective_action: Optional[str] = None


class RemediationBlock(BaseModel):
    steps: List[str] = Field(default_factory=list)


class DocumentComplianceStatus(BaseModel):
    classification: ClassificationBlock
    validity: ValidityBlock = Field(default_factory=ValidityBlock)
    summary: ExecutiveSummary
    key_data: KeyDataBlock = Field(default_factory=KeyDataBlock)
    audit: LegalAuditBlock
    plain_language: PlainLanguageBlock = Field(default_factory=PlainLanguageBlock)
    red_flags: List[RedFlag] = Field(default_factory=list)
    party_impacts: List[dict] = Field(default_factory=list)
    remediation: RemediationBlock = Field(default_factory=RemediationBlock)
