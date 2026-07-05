import pytest
import asyncpg
from pgvector.asyncpg import register_vector
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from src.main import app

TEST_DATABASE_URL = "postgresql://nyayahub:nyayahub@localhost:5433/nyayahub"

@pytest.fixture
async def db_pool():
    pool = await asyncpg.create_pool(TEST_DATABASE_URL, init=register_vector)
    yield pool
    await pool.close()


@pytest.fixture
def app_client():
    """TestClient with DB lifespan patched out — for unit-level route tests."""
    mock_conn = AsyncMock()
    mock_conn.execute = AsyncMock(return_value=None)

    mock_acquire_ctx = MagicMock()
    mock_acquire_ctx.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_acquire_ctx.__aexit__ = AsyncMock(return_value=False)

    mock_pool = AsyncMock()
    mock_pool.acquire = MagicMock(return_value=mock_acquire_ctx)

    async def _fake_create_pool(*args, **kwargs):
        return mock_pool

    async def _fake_ensure_embeddings(self):
        pass

    with patch("src.main.asyncpg.create_pool", side_effect=_fake_create_pool), \
         patch("src.adapters.output.postgres_vector_adapter.PostgresVectorAdapter.ensure_embeddings", _fake_ensure_embeddings), \
         patch("src.main.Path.read_text", return_value="-- migration placeholder"):
        with TestClient(app) as client:
            yield client
