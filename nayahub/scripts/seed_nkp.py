#!/usr/bin/env python3
"""
Seed the nkp_precedents table by scraping Nepal Kanoon Patrika.

Usage:
    uv run python scripts/seed_nkp.py
    uv run python scripts/seed_nkp.py --limit 20
"""
import argparse
import asyncio

import asyncpg
from pgvector.asyncpg import register_vector

from src.core.config import settings
from src.adapters.output.gemini_adapter import GeminiAdapter
from src.adapters.output.postgres_vector_adapter import PostgresVectorAdapter
from src.adapters.output.nkp_scraper_adapter import NKPScraperAdapter
from src.application.services.precedent_ingestion import PrecedentIngestionService


async def main(limit: int) -> None:
    print(f"[seed_nkp] Connecting to database...")
    pool = await asyncpg.create_pool(settings.DATABASE_URL, init=register_vector)

    try:
        llm = GeminiAdapter()
        vector = PostgresVectorAdapter(pool)
        scraper = NKPScraperAdapter()

        service = PrecedentIngestionService(
            scraper=scraper,
            llm_port=llm,
            vector_port=vector,
            db_pool=pool,
        )

        print(f"[seed_nkp] Scraping up to {limit} decisions from nkp.gov.np ...")
        inserted = await service.run(limit=limit)
        print(f"[seed_nkp] Done. {inserted} new precedents inserted (duplicates skipped).")
    finally:
        await pool.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed NKP precedents into the database.")
    parser.add_argument("--limit", type=int, default=50, help="Max cases to scrape (default: 50)")
    args = parser.parse_args()
    asyncio.run(main(args.limit))
