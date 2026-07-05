# src/application/services/incident_triage.py
import asyncio
from datetime import datetime, timedelta, timezone
from src.ports.input import TriageIncidentUseCase
from src.ports.output import LLMPort, VectorDatabasePort
from src.domain.models.rules import HadhMyadEngine
from src.domain.models import ComplianceIncident, LegalApplication
from src.domain.models.incident import ExtractedRights
from src.application.prompts import INCIDENT_TRIAGE_SYSTEM_PROMPT, COURT_PLEADING_DRAFTER_PROMPT


class IncidentTriageService(TriageIncidentUseCase):

    def __init__(self, llm_port: LLMPort, vector_db_port: VectorDatabasePort):
        self.llm_port = llm_port
        self.vector_db_port = vector_db_port
        self.triage_prompt = INCIDENT_TRIAGE_SYSTEM_PROMPT
        self.drafting_prompt = COURT_PLEADING_DRAFTER_PROMPT

    async def execute(self, conversational_log: str) -> ComplianceIncident:
        # Step 1: Single Ollama query vector for both tables (both use nomic-embed-text)
        query_vector = await self.vector_db_port.generate_embedding(conversational_log)
        matched_najirs, matched_statutes = await asyncio.gather(
            self.vector_db_port.query_landmark_precedents(query_vector, limit=3),
            self.vector_db_port.query_statutes(query_vector, limit=8),
        )

        # Step 2: Build statute context block for the LLM
        statute_context = _build_statute_context(matched_statutes)
        user_content = (
            f"RELEVANT STATUTORY PROVISIONS:\n{statute_context}\n\n"
            f"USER GRIEVANCE:\n{conversational_log}"
        ) if statute_context else conversational_log

        # Step 3: LLM extracts breached rights, incident date, and applicable Hadh-Myad
        extracted = await self.llm_port.generate_structured_output(
            system_instruction=self.triage_prompt,
            user_content=user_content,
            schema=ExtractedRights,
        )

        # Step 4: Derive actual incident date from extracted days-ago offset
        incident_date = datetime.now(timezone.utc) - timedelta(days=extracted.incident_days_ago)

        # Step 5: Deterministic Hadh-Myad calculation using LLM-extracted statutory limit
        remaining_days, urgency_tier = HadhMyadEngine.calculate_remaining_days(
            incident_date=incident_date,
            statutory_limit_days=extracted.statutory_limit_days,
        )

        return ComplianceIncident(
            unstructured_log=conversational_log,
            breached_rights=extracted.breached_rights,
            incident_date=incident_date,
            remaining_hadh_myad_days=remaining_days,
            urgency=urgency_tier,
            matched_precedents=matched_najirs,
            matched_statutes=matched_statutes,
        )

    async def generate_pleading(self, incident: ComplianceIncident) -> LegalApplication:
        # Exclude raw embedding vectors from the serialized context sent to the LLM
        incident_json = incident.model_dump_json(
            exclude={"matched_statutes": {"__all__": {"embedding", "id"}}}
        )
        return await self.llm_port.generate_structured_output(
            system_instruction=self.drafting_prompt,
            user_content=incident_json,
            schema=LegalApplication,
        )


def _build_statute_context(statutes) -> str:
    if not statutes:
        return ""
    lines = []
    for s in statutes:
        lines.append(f"[{s.act_title} — {s.section_number}]")
        lines.append(s.text_content)
        lines.append("")
    return "\n".join(lines).strip()