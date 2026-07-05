from typing import List
import asyncpg
import httpx

from src.ports.output import VectorDatabasePort
from src.domain.models.incident import MatchedPrecedent
from src.domain.models.statute import StatuteChunk

_OLLAMA_URL = "http://localhost:11434/api/embeddings"
_OLLAMA_MODEL = "nomic-embed-text"


class PostgresVectorAdapter(VectorDatabasePort):

    def __init__(self, db_pool: asyncpg.Pool):
        self.pool = db_pool

    async def _embed(self, text: str) -> List[float]:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                _OLLAMA_URL,
                json={"model": _OLLAMA_MODEL, "prompt": text[:4000]},
            )
            resp.raise_for_status()
            return resp.json()["embedding"]

    async def generate_embedding(self, text: str) -> List[float]:
        return await self._embed(text)

    async def generate_statute_embedding(self, text: str) -> List[float]:
        return await self._embed(text)

    async def query_landmark_precedents(
        self,
        query_embedding: List[float],
        limit: int = 3
    ) -> List[MatchedPrecedent]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT nkp_index, judicial_doctrine, actionable_recommendation, statute_source
                FROM nkp_precedents
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> $1
                LIMIT $2
                """,
                query_embedding,
                limit
            )
        return [
            MatchedPrecedent(
                nkp_index=row['nkp_index'],
                judicial_doctrine=row['judicial_doctrine'],
                actionable_recommendation=row['actionable_recommendation'],
                statute_source=row['statute_source'] or None,
            )
            for row in rows
        ]

    async def ensure_embeddings(self) -> None:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, judicial_doctrine FROM nkp_precedents WHERE embedding IS NULL"
            )
            for row in rows:
                try:
                    embedding = await self._embed(row['judicial_doctrine'])
                    await conn.execute(
                        "UPDATE nkp_precedents SET embedding = $1 WHERE id = $2",
                        embedding,
                        row['id']
                    )
                except Exception as e:
                    print(f"[VectorAdapter] precedent embed failed id={row['id']}: {e}")
                    continue

    async def query_statutes(
        self,
        query_embedding: List[float],
        limit: int = 3
    ) -> List[StatuteChunk]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT id, act_title, chapter_title, section_number, text_content
                FROM nepal_statutes
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> $1
                LIMIT $2
                """,
                query_embedding,
                limit
            )
        return [
            StatuteChunk(
                id=row['id'],
                act_title=row['act_title'],
                chapter_title=row['chapter_title'],
                section_number=row['section_number'],
                text_content=row['text_content'],
            )
            for row in rows
        ]

    async def insert_statute_chunks(
        self,
        chunks: List[StatuteChunk]
    ) -> None:
        if not chunks:
            return
        async with self.pool.acquire() as conn:
            await conn.executemany(
                """
                INSERT INTO nepal_statutes (act_title, chapter_title, section_number, text_content)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (act_title, section_number) DO NOTHING
                """,
                [
                    (c.act_title, c.chapter_title, c.section_number, c.text_content)
                    for c in chunks
                ],
            )

    async def ensure_statute_embeddings(self) -> None:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, text_content FROM nepal_statutes WHERE embedding IS NULL"
            )
            for row in rows:
                try:
                    embedding = await self._embed(row['text_content'])
                    await conn.execute(
                        "UPDATE nepal_statutes SET embedding = $1 WHERE id = $2",
                        embedding,
                        row['id'],
                    )
                except Exception as e:
                    print(f"[VectorAdapter] statute embed failed id={row['id']}: {e}")
                    continue
