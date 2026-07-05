CREATE TABLE IF NOT EXISTS nepal_statutes (
    id             SERIAL PRIMARY KEY,
    act_title      TEXT NOT NULL,
    chapter_title  TEXT NOT NULL DEFAULT '',
    section_number TEXT NOT NULL,
    text_content   TEXT NOT NULL,
    embedding      vector(768),
    UNIQUE (act_title, section_number)
);

CREATE INDEX IF NOT EXISTS nepal_statutes_embedding_idx
    ON nepal_statutes USING hnsw (embedding vector_cosine_ops);
