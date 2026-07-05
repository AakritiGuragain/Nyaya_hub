import asyncpg
from src.ports.output.scraper_port import PrecedentScraperPort
from src.ports.output import LLMPort
from src.adapters.output.postgres_vector_adapter import PostgresVectorAdapter
from src.domain.models.precedent import NKPExtraction

_EXTRACTION_PROMPT = """\
You are a legal analyst specialising in Nepalese law.
Read the following Supreme Court decision text and extract three things:
1. judicial_doctrine: The core legal principle or Pratipadit Siddhanta the court established. One concise sentence in English.
2. actionable_recommendation: The specific, concrete step a Nepalese citizen in a similar situation should take. One sentence in English.
3. statute_source: The primary Nepalese statute, act, or code the court interpreted (e.g. "Labor Act, 2074", "Muluki Civil Code, 2074", "Constitution of Nepal, 2072"). One value only. If no specific statute is identifiable, return an empty string.
Return valid JSON matching the schema provided. Do not include anything else."""

_MAX_CASE_TEXT_CHARS = 3000


class PrecedentIngestionService:

    def __init__(
        self,
        scraper: PrecedentScraperPort,
        llm_port: LLMPort,
        vector_port: PostgresVectorAdapter,
        db_pool: asyncpg.Pool,
    ):
        self.scraper = scraper
        self.llm_port = llm_port
        self.vector_port = vector_port
        self.db_pool = db_pool

    async def run(self, limit: int = 50) -> int:
        cases = self.scraper.fetch_cases(limit)
        inserted = 0

        for case in cases:
            try:
                extraction: NKPExtraction = await self.llm_port.generate_structured_output(
                    system_instruction=_EXTRACTION_PROMPT,
                    user_content=case.case_text[:_MAX_CASE_TEXT_CHARS],
                    schema=NKPExtraction,
                )
            except Exception as exc:
                print(f"[Ingestion] LLM failed for {case.nkp_index}: {exc}")
                continue

            async with self.db_pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO nkp_precedents
                        (nkp_index, judicial_doctrine, actionable_recommendation, statute_source)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (nkp_index) DO NOTHING
                    """,
                    case.nkp_index,
                    extraction.judicial_doctrine,
                    extraction.actionable_recommendation,
                    case.statute_source,
                )
                inserted += 1

        await self.vector_port.ensure_embeddings()
        return inserted
