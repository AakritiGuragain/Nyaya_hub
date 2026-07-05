# src/domain/models/application.py
from pydantic import BaseModel, Field

class LegalApplication(BaseModel):
    """Pristine structural wrapper containing ready-to-print formal Nepalese pleadings."""
    target_authority: str = Field(..., description="The recipient office, e.g., District Police, Ward Office, or Municipality.")
    subject_heading: str = Field(..., description="The formal subject line of the application ('विषय: ...').")
    prayer_body: str = Field(..., description="Pristine formal Nepali Unicode body detailing the statement of facts and legal grievances.")
    remedy_demanded: str = Field(..., description="Explicitly states what specific administrative or legal prayer is sought.")
    signatory_placeholder: str = Field(
        default="निवेदक: __________________\nदस्तखत: __________________\nमिति: __________________\nसम्पर्क: __________________",
        description="Designated section managing formal applicant data submission lines."
    )