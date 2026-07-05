import pytest
import asyncpg
from pgvector.asyncpg import register_vector
from src.adapters.output.postgres_vector_adapter import PostgresVectorAdapter
from src.domain.models.incident import MatchedPrecedent

pytestmark = pytest.mark.integration

@pytest.fixture
async def vector_adapter(db_pool):
    return PostgresVectorAdapter(db_pool)

@pytest.mark.asyncio
async def test_generate_embedding_returns_768_floats(vector_adapter):
    embedding = await vector_adapter.generate_embedding("wrongful termination of employment")
    assert len(embedding) == 768
    assert all(isinstance(v, float) for v in embedding)

@pytest.mark.asyncio
async def test_query_landmark_precedents_after_ensure_embeddings(vector_adapter):
    await vector_adapter.ensure_embeddings()
    query_embedding = await vector_adapter.generate_embedding("fired without notice")
    results = await vector_adapter.query_landmark_precedents(query_embedding, limit=2)
    assert len(results) <= 2
    assert all(isinstance(r, MatchedPrecedent) for r in results)
    assert all(r.nkp_index for r in results)
    assert all(r.judicial_doctrine for r in results)
