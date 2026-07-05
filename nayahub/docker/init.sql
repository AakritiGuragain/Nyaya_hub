CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            TEXT NOT NULL,
    email           TEXT UNIQUE,
    password_hash   TEXT,
    role            TEXT CHECK (role IN ('citizen', 'lawyer')),
    google_id       TEXT UNIQUE,
    avatar_url      TEXT,
    created_at      TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE chat_sessions (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID,
    stage       TEXT NOT NULL DEFAULT 'gathering' CHECK (stage IN ('gathering', 'triaged', 'drafted')),
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE chat_messages (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id  UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role        TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content     TEXT NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE nkp_precedents (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nkp_index                   TEXT UNIQUE NOT NULL,
    judicial_doctrine           TEXT NOT NULL,
    actionable_recommendation   TEXT NOT NULL,
    statute_source              TEXT,
    embedding                   vector(768),
    created_at                  TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX idx_nkp_embedding ON nkp_precedents USING hnsw (embedding vector_cosine_ops);

CREATE TABLE compliance_incidents (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id                  UUID REFERENCES chat_sessions(id) ON DELETE SET NULL,
    unstructured_log            TEXT,
    breached_rights             JSONB,
    incident_date               TIMESTAMPTZ,
    remaining_hadh_myad_days    INT,
    urgency                     TEXT,
    created_at                  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE document_audits (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID,
    filename    TEXT,
    result      JSONB NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE legal_applications (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    incident_id             UUID REFERENCES compliance_incidents(id) ON DELETE CASCADE,
    target_authority        TEXT,
    subject_heading         TEXT,
    prayer_body             TEXT,
    remedy_demanded         TEXT,
    signatory_placeholder   TEXT,
    created_at              TIMESTAMPTZ DEFAULT now()
);
