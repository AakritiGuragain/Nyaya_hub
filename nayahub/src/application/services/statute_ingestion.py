import asyncio
from src.adapters.output.nepallaws_scraper_adapter import NepalLawsScraperAdapter
from src.ports.output import VectorDatabasePort


class StatuteIngestionService:

    def __init__(self, vector_db_port: VectorDatabasePort):
        self.vector_db_port = vector_db_port

    async def run(self) -> int:
        scraper = NepalLawsScraperAdapter()
        loop = asyncio.get_event_loop()

        # Scraping is synchronous (uses requests); run in thread pool to avoid blocking
        chunks = await loop.run_in_executor(None, scraper.fetch_all_acts)

        if not chunks:
            print("[StatuteIngestion] No sections scraped — check scraper logs above.")
            return 0

        await self.vector_db_port.insert_statute_chunks(chunks)
        print(f"[StatuteIngestion] Inserted {len(chunks)} statute sections into DB.")

        await self.vector_db_port.ensure_statute_embeddings()
        print("[StatuteIngestion] Embeddings generated for all statute sections.")

        return len(chunks)
