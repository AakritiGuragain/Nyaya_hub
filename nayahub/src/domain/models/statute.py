# src/domain/models/statute.py
from pydantic import BaseModel, Field
from typing import Optional, List

class StatuteChunk(BaseModel):
    id: Optional[int] = Field(None, description="Database ID")
    act_title: str = Field(..., description="The title of the Act (e.g., 'Muluki Civil Code 2074')")
    chapter_title: str = Field(..., description="The chapter or part name (e.g., 'Chapter 3: Contracts')")
    section_number: str = Field(..., description="The section or Dafaa number (e.g., 'Section 45')")
    text_content: str = Field(..., description="The actual text content of this section")
    embedding: Optional[List[float]] = Field(None, description="Vector embedding of the text content")
