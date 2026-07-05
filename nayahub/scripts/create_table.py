import asyncio
import asyncpg
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL not found in environment.")
        return

    logger.info(f"Connecting to database at {db_url}")
    try:
        conn = await asyncpg.connect(db_url)
        logger.info("Creating nepal_statutes table if it doesn't exist...")
        
        await conn.execute("""
            CREATE EXTENSION IF NOT EXISTS vector;
            CREATE TABLE IF NOT EXISTS nepal_statutes (
                id SERIAL PRIMARY KEY,
                act_title TEXT NOT NULL,
                chapter_title TEXT NOT NULL,
                section_number TEXT NOT NULL,
                text_content TEXT NOT NULL,
                embedding vector(768)
            );
        """)
        
        logger.info("Table created successfully.")
        await conn.close()
    except Exception as e:
        logger.error(f"Database error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
