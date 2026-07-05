from pydantic import BaseModel


class RawCase(BaseModel):
    nkp_index: str
    case_text: str
    statute_source: str


class NKPExtraction(BaseModel):
    judicial_doctrine: str
    actionable_recommendation: str
    statute_source: str
