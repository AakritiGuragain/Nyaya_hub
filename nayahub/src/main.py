from contextlib import asynccontextmanager
from pathlib import Path
import asyncpg
from pgvector.asyncpg import register_vector
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.core.config import settings
from src.adapters.input import auth_router, legal_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_pool = await asyncpg.create_pool(
        settings.DATABASE_URL,
        init=register_vector,
    )
    docker_dir = Path(__file__).parent.parent / "docker"
    async with app.state.db_pool.acquire() as conn:
        await conn.execute((docker_dir / "migrate_auth.sql").read_text())
        await conn.execute((docker_dir / "migrate_statutes.sql").read_text())

    from src.adapters.output.postgres_vector_adapter import PostgresVectorAdapter
    vector_adapter = PostgresVectorAdapter(app.state.db_pool)
    await vector_adapter.ensure_embeddings()
    await vector_adapter.ensure_statute_embeddings()
    yield
    await app.state.db_pool.close()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Hexagonal RAG-driven legal compliance automation engineered for Nepalese statutory structures.",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(legal_router)

@app.get("/health", tags=["System Utilities"])
async def health_check():
    return {
        "status": "healthy",
        "system": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "timezone": settings.TIMEZONE
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
