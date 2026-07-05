import asyncio
import argparse
import asyncpg
import logging
from src.core.config import settings
from src.adapters.output import NLCScraperAdapter, PostgresVectorAdapter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    parser = argparse.ArgumentParser(description="Ingest statutes from NLC")
    parser.add_argument("--url", required=True, help="URL of the NLC act to parse")
    parser.add_argument("--title", required=True, help="Title of the act")
    args = parser.parse_args()

    pool = await asyncpg.create_pool(settings.DATABASE_URL)
    vector_adapter = PostgresVectorAdapter(pool)
    scraper = NLCScraperAdapter()

    logger.info(f"Fetching {args.title} from {args.url}")
    try:
        html = await scraper.fetch_act_html(args.url)
    except Exception as e:
        logger.error(f"Failed to fetch HTML: {e}")
        return

    logger.info("Parsing HTML...")
    chunks = scraper.parse_act_html(html, args.title)
    logger.info(f"Parsed {len(chunks)} chunks/sections.")

    if not chunks:
        logger.warning("No chunks parsed. Exiting.")
        return

    logger.info("Generating embeddings for chunks...")
    for chunk in chunks:
        try:
            chunk.embedding = await vector_adapter.generate_embedding(chunk.text_content)
        except Exception as e:
            logger.error(f"Failed embedding for section {chunk.section_number}: {e}")

    # Filter out chunks that failed to embed
    valid_chunks = [c for c in chunks if c.embedding is not None]

    logger.info(f"Inserting {len(valid_chunks)} chunks into database...")
    await vector_adapter.insert_statute_chunks(valid_chunks)
    
    logger.info("Ingestion complete.")

if __name__ == "__main__":
    asyncio.run(main())
