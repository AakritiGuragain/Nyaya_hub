# src/application/services/document_analyzer.py
from src.ports.input import AnalyzeDocumentUseCase
from src.ports.output import LLMPort, VectorDatabasePort
from src.domain.models import DocumentComplianceStatus
from src.application.prompts import DOCUMENT_AUDITOR_SYSTEM_PROMPT

class DocumentAnalyzerService(AnalyzeDocumentUseCase):
    """Orchestrates structural legal auditing workflows against statutory rules."""

    def __init__(self, llm_port: LLMPort, vector_db_port: VectorDatabasePort = None):
        """
        Injects the abstract infrastructure parameters.
        
        Args:
            llm_port: Abstract outbound port handling language processing tasks.
            vector_db_port: Port to retrieve relevant statutes for the document.
        """
        self.llm_port = llm_port
        self.vector_db_port = vector_db_port
        self.system_instruction = DOCUMENT_AUDITOR_SYSTEM_PROMPT

    async def execute(self, raw_text: str) -> DocumentComplianceStatus:
        """
        Forwards cleaned unstructured text to the structured extraction pipeline.
        
        Args:
            raw_text: Normalized string from an input file adapter.
            
        Returns:
            DocumentComplianceStatus validated against the domain framework.
        """
        prompt = self.system_instruction
        
        if self.vector_db_port:
            try:
                # We embed a truncated version of the document to find relevant laws
                # or we could embed the first few paragraphs to understand the document type
                summary_for_search = raw_text[:2000] 
                query_embedding = await self.vector_db_port.generate_embedding(summary_for_search)
                statutes = await self.vector_db_port.query_statutes(query_embedding, limit=5)
                
                context_str = "\n\nRelevant Statutory Laws Extracted from Vector DB:\n" + "\n".join(
                    f"[{s.act_title} - {s.chapter_title} - {s.section_number}]: {s.text_content}" 
                    for s in statutes
                )
                prompt += context_str
            except Exception as e:
                pass # Fallback to base prompt if vector DB fails

        compliance_report = await self.llm_port.generate_structured_output(
            system_instruction=prompt,
            user_content=f"Document Text to Audit:\n{raw_text}",
            schema=DocumentComplianceStatus
        )
        return compliance_report