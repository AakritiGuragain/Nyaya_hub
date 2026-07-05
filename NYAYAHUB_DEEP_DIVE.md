# NyayaHub — Complete Technical Reference

> Backend-focused deep dive. Covers every file, every API, every model, every library, every design decision, and everything you should be able to explain in a technical conversation.

---

## Table of Contents

1. [What the system does end-to-end](#1-what-the-system-does-end-to-end)
2. [Architecture pattern — Hexagonal](#2-architecture-pattern--hexagonal)
3. [Directory structure — every file explained](#3-directory-structure--every-file-explained)
4. [Database schema — every table](#4-database-schema--every-table)
5. [All API endpoints](#5-all-api-endpoints)
6. [Where each LLM is called and why](#6-where-each-llm-is-called-and-why)
7. [Embedding pipeline — how it works exactly](#7-embedding-pipeline--how-it-works-exactly)
8. [RAG pipeline — end to end](#8-rag-pipeline--end-to-end)
9. [NKP scraping — how it works exactly](#9-nkp-scraping--how-it-works-exactly)
10. [Streaming API — how SSE works](#10-streaming-api--how-sse-works)
11. [Authentication — JWT and Google OAuth](#11-authentication--jwt-and-google-oauth)
12. [The TRIAGE_SENTINEL pattern](#12-the-triage_sentinel-pattern)
13. [Hadh-Myad calculation — deterministic rule engine](#13-hadh-myad-calculation--deterministic-rule-engine)
14. [Document analyzer pipeline](#14-document-analyzer-pipeline)
15. [Domain models — every model explained](#15-domain-models--every-model-explained)
16. [Libraries — what each one does](#16-libraries--what-each-one-does)
17. [Key terms and vocabulary](#17-key-terms-and-vocabulary)
18. [Frontend — surface overview](#18-frontend--surface-overview)
19. [Expected questions with answers](#19-expected-questions-with-answers)
20. [Things you must be able to explain cold](#20-things-you-must-be-able-to-explain-cold)

---

## 1. What the system does end-to-end

NyayaHub is a Nepal legal assistant. A citizen describes their problem in plain language (English or Nepali). The system:

1. Decides if it is a general legal question (answer directly) or a personal grievance (enter intake mode).
2. For grievances: collects incident description, date, and parties involved across multiple turns.
3. Once complete, triggers a triage pipeline that runs in parallel:
   - Searches **both** a statute RAG index (1,647 sections from 12 Acts) and NKP Supreme Court precedents via vector similarity
   - Identifies violated statutory rights via LLM, citing exact Act + Section from retrieved context
   - Extracts the incident date and correct Hadh-Myad window from the conversation
   - Calculates filing deadline days remaining deterministically
4. Generates a formal Nepali court application (Nivedan / Jaheri Darkhast) ready to submit — with the correct authority (जिल्ला प्रहरी कार्यालय, श्रम कार्यालय, etc.), proper Nepali act names (मुलुकी फौजदारी संहिता, २०७४), and Nepali numeral section references (दफा २२५).
5. Separately: a document analyzer feature lets users upload contracts/PDFs and get an AI-powered compliance audit.

---

## 2. Architecture pattern — Hexagonal

Also called **Ports and Adapters**. The purpose is to keep business logic completely isolated from external services (database, APIs, scrapers). If Groq is replaced by GPT-4 tomorrow, you only swap the adapter — no business logic changes.

```
┌─────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                      │
└───────────────────────────┬─────────────────────────────┘
                            │ HTTP / SSE
┌───────────────────────────▼─────────────────────────────┐
│                INPUT ADAPTERS                            │
│   auth_routes.py           http_routes.py                │
│   (FastAPI routers — translate HTTP ↔ domain calls)      │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│              APPLICATION SERVICES (core)                 │
│   ChatService    IncidentTriageService                   │
│   DocumentAnalyzerService    PrecedentIngestionService   │
│   DocumentProcessingService                              │
│   (Pure business logic — no imports of adapters)         │
└───────┬───────────────────┬───────────────┬─────────────┘
        │                   │               │
    LLMPort           VectorDatabasePort  StoragePort
     (abstract)          (abstract)       (abstract)
        │                   │               │
┌───────▼───────────────────▼───────────────▼─────────────┐
│              OUTPUT ADAPTERS                             │
│   GroqAdapter    PostgresVectorAdapter                   │
│   GeminiAdapter  PostgresStorageAdapter                  │
│   NKPScraperAdapter                                      │
│   (Concrete implementations — the only place that knows  │
│    about Groq SDK, asyncpg, BeautifulSoup, etc.)         │
└─────────────────────────────────────────────────────────┘
```

**Key principle:** `IncidentTriageService` only knows about `LLMPort` and `VectorDatabasePort` (abstract interfaces). It does not import `GroqAdapter` or `asyncpg`. That dependency is resolved by the route's dependency injection.

---

## 3. Directory structure — every file explained

```
src/
├── main.py                          # App entry point
├── core/
│   ├── config.py                   # All env vars via pydantic-settings
│   ├── security.py                 # JWT creation, verification, bcrypt, role guard
│   └── logging_config.py           # Colorlog setup
├── domain/
│   └── models/
│       ├── enums.py                # UrgencyLevel, DocumentType enums
│       ├── incident.py             # ComplianceIncident, MatchedPrecedent, ExtractedRights
│       ├── application.py          # LegalApplication (the court document model)
│       ├── document.py             # DocumentComplianceStatus and all sub-blocks
│       ├── chat.py                 # ChatMessage, ChatResponse
│       ├── precedent.py            # RawCase, NKPExtraction
│       ├── rules.py                # HadhMyadEngine (pure deterministic logic)
│       └── user.py                 # UserInToken, UserOut, AuthResponse
├── ports/
│   ├── input/                      # Abstract use-case interfaces
│   │   └── __init__.py             # TriageIncidentUseCase, AnalyzeDocumentUseCase
│   └── output/
│       ├── storage_port.py         # Abstract StoragePort (13 methods)
│       └── scraper_port.py         # Abstract PrecedentScraperPort
├── application/
│   ├── prompts/
│   │   ├── chat_prompts.py         # LEGAL_CHAT_SYSTEM_PROMPT, TRIAGE_SENTINEL
│   │   ├── triage_prompts.py       # INCIDENT_TRIAGE_SYSTEM_PROMPT, COURT_PLEADING_DRAFTER_PROMPT
│   │   └── analyzer_prompts.py     # DOCUMENT_AUDITOR_SYSTEM_PROMPT
│   └── services/
│       ├── chat_service.py         # ChatService — drives conversation flow
│       ├── incident_triage.py      # IncidentTriageService — RAG + rights extraction + Hadh-Myad
│       ├── document_analyzer.py    # DocumentAnalyzerService — sends doc to LLM
│       ├── document_processor.py   # DocumentProcessingService — PDF/DOCX/image → text
│       ├── precedent_ingestion.py  # PrecedentIngestionService — scrape → extract → embed → store
│       └── statute_ingestion.py    # StatuteIngestionService — scrape → chunk → embed → store
└── adapters/
    ├── input/
    │   ├── auth_routes.py          # /api/v1/auth/* routes
    │   └── http_routes.py          # /api/v1/legal/* routes
    └── output/
        ├── groq_adapter.py         # Groq SDK wrapper — chat, stream, structured output
        ├── gemini_adapter.py       # Gemini SDK wrapper — structured output (LLM only, not embeddings)
        ├── nkp_scraper_adapter.py  # BeautifulSoup scraper for nkp.gov.np
        ├── nepallaws_scraper_adapter.py # Legacy 3/4-level deep scraper for nepallaws.com statutes
        ├── nlc_scraper_adapter.py  # Heuristic-based scraper for Nepal Law Commission (lawcommission.gov.np)
        ├── postgres_storage_adapter.py  # All database read/write operations
        └── postgres_vector_adapter.py   # Vector search + Ollama embedding generation
├── scripts/
│   └── create_table.py             # Script to initialize the nepal_statutes table
```

### File-by-file backend breakdown

#### `src/main.py`
The FastAPI app entry point. Does three things on startup via the `lifespan` async context manager:
1. Creates an `asyncpg` connection pool pointed at PostgreSQL
2. Registers pgvector with the pool so it knows how to serialize/deserialize `vector` types
3. Runs `migrate_auth.sql` (adds columns to `users` table idempotently)
4. Calls `ensure_embeddings()` to backfill any rows in `nkp_precedents` that have no embedding yet

Also adds CORS middleware (currently `allow_origins=["*"]`), mounts both routers, and exposes `/health`.

#### `src/core/config.py`
Uses `pydantic-settings` `BaseSettings`. Reads from `.env` file automatically. Key vars:
- `GEMINI_API_KEY` — for embeddings and (optional) LLM
- `GROQ_API_KEY` — for all chat and structured extraction
- `DATABASE_URL` — `postgresql://nyayahub:nyayahub@localhost:5433/nyayahub`
- `JWT_SECRET` — signs all tokens
- `GOOGLE_CLIENT_ID` — needed only for Google Sign-In route

#### `src/core/security.py`
- `hash_password(plain)` — bcrypt with auto-generated salt
- `verify_password(plain, hashed)` — bcrypt comparison
- `create_access_token(user_id, role, name, email)` — HS256 JWT, 30-day expiry by default
- `verify_token(token)` — decodes JWT, returns `UserInToken`
- `get_current_user` — FastAPI `Depends()` dependency, reads `Authorization: Bearer <token>` header
- `require_role(role)` — factory that returns a Depends() which errors with 403 if the user's role doesn't match

#### `src/domain/models/rules.py`
The `HadhMyadEngine` class. Purely deterministic — no LLM, no database, no I/O. Takes `incident_date` and `statutory_limit_days`, returns `(remaining_days, UrgencyLevel)`. Urgency tiers:
- `<= 0 days` → `LOW` (expired — note: semantically this should be EXPIRED but LOW is what's currently returned)
- `<= 7 days` → `CRITICAL`
- `<= 30 days` → `HIGH`
- `<= 60 days` → `MEDIUM`
- `> 60 days` → `LOW`

The statutory limit is hardcoded to **90 days** everywhere it is called (`incident_triage.py` line 47).

#### `src/application/services/chat_service.py`
The conversation orchestrator. Two public methods:
- `execute()` — non-streaming chat
- `execute_stream()` — SSE streaming chat

Both do the same logic:
1. Create session if none exists
2. Save user message
3. Load last 10 messages from DB as history
4. Call `llm_port.generate_chat_response()` (or stream variant)
5. Check if `[READY_TO_TRIAGE]` sentinel appears in the reply
6. If yes: run triage pipeline, save incident + pleading, return `stage="drafted"`
7. If no: save reply, return `stage="gathering"`

#### `src/application/services/incident_triage.py`
Runs when the sentinel fires. Four sequential steps:
1. `vector_db_port.generate_embedding(conversational_log)` — embed the full user log
2. `vector_db_port.query_landmark_precedents(query_vector, limit=3)` — cosine similarity search
3. `llm_port.generate_structured_output(..., schema=ExtractedRights)` — extract breached rights
4. `HadhMyadEngine.calculate_remaining_days(...)` — calculate deadline
5. Assembles and returns a `ComplianceIncident`
6. Then `generate_pleading()` is called — another LLM call to draft the Nepali court doc

#### `src/application/services/document_processor.py`
Text extraction service. No LLM involved — pure file parsing:
- `.txt` → decode UTF-8
- `.pdf` → PyMuPDF (`fitz`) extracts text per page; if a page has fewer than 20 chars (likely a scanned image), OCR is applied to that page via Tesseract
- `.docx/.doc` → python-docx walks paragraphs + table cells
- Images (`.png`, `.jpg`, `.tiff`, `.bmp`) → PIL opens, converts to grayscale, enhances contrast 1.5×, then Tesseract OCR
- Tesseract config: `lang="nep+eng"`, `--oem 3 --psm 6` (neural net engine, single uniform block)

#### `src/application/services/document_analyzer.py`
Thin orchestrator. Just calls `llm_port.generate_structured_output()` with the document text and `DOCUMENT_AUDITOR_SYSTEM_PROMPT`, returning a `DocumentComplianceStatus`.

#### `src/application/services/precedent_ingestion.py`
The offline ingestion pipeline (run manually/via script). For each scraped case:
1. Calls `llm_port.generate_structured_output(schema=NKPExtraction)` — extracts doctrine, recommendation, statute (truncates case text to 3000 chars first)
2. Inserts into `nkp_precedents` with `ON CONFLICT (nkp_index) DO NOTHING`
3. After all cases: calls `vector_port.ensure_embeddings()` to generate vectors for any unembedded rows

#### `src/application/services/statute_ingestion.py`
The offline pipeline for statutes. It uses the scraper adapter to fetch all sections, then calls `vector_db_port.insert_statute_chunks()` to save them to the DB. Finally, it calls `ensure_statute_embeddings()` to embed them.

#### `src/adapters/output/groq_adapter.py`
Three methods:
- `generate_structured_output()` — uses `response_format={"type": "json_object"}`, temp=0.1. **Requires the word "json" to appear somewhere in the messages** (Groq API constraint).
- `generate_chat_response()` — standard chat completion, temp=0.7
- `generate_chat_stream()` — async generator, streams via `stream=True`, yields each token chunk

Model: `llama-3.3-70b-versatile` (default, hardcoded in `__init__`).

#### `src/adapters/output/gemini_adapter.py`
Two working methods:
- `generate_structured_output()` — uses `response_mime_type="application/json"` and `response_schema=schema` (Gemini's native JSON mode). Passes the Pydantic schema directly.
- `generate_chat_response()` — converts `ChatMessage` history to Gemini `Content` objects (`model` role instead of `assistant`).
- `generate_chat_stream()` — raises `NotImplementedError`. Streaming is not implemented for Gemini.

Model: `gemini-2.5-flash` (default). Note: GeminiAdapter is **not used for chat** in production — GroqAdapter handles all chat. Gemini handles **embeddings only** via `PostgresVectorAdapter` (which has its own `genai.Client`).

#### `src/adapters/output/postgres_vector_adapter.py`
Two responsibilities:
1. **Embedding generation** — calls `gemini-embedding-001` with `output_dimensionality=768` (legacy) or local `nomic-embed-text`
2. **Vector similarity search** — SQL query using pgvector's `<=>` cosine distance operator

The `ensure_embeddings()` method fetches all rows from `nkp_precedents` where `embedding IS NULL` and generates + stores embeddings for them. Called on app startup.

#### `src/adapters/output/postgres_storage_adapter.py`
All database I/O. Uses `asyncpg` (not SQLAlchemy — raw async SQL). Key methods:
- `create_session` / `get_session_history` / `save_message` / `update_session_stage`
- `save_incident` / `save_legal_application`
- `save_document_audit`
- `create_user` / `get_user_by_email` / `upsert_google_user`
- `get_session_owner` / `get_session_summary` / `get_user_sessions`

`get_user_sessions()` returns the 30 most recent sessions with a title derived from the first user message (truncated at 60 chars).

#### `src/adapters/output/nkp_scraper_adapter.py`
BeautifulSoup scraper for `nkp.gov.np`. Works by:
1. Fetching the homepage to find the highest `full_detail/{id}` link
2. Counting down from max ID, fetching each `full_detail/{N}` URL
3. Parsing `<h1 class="post-title">` for the NKP index, `<div id="faisala_detail">` for case text
4. 0.5 second sleep between requests
5. Returns `List[RawCase]` up to `limit`

#### `src/adapters/output/nlc_scraper_adapter.py`
Scraper for Nepal Law Commission (`lawcommission.gov.np/en`). Rather than relying on rigid DOM hierarchies, it uses a heuristic-based approach:
- Finds all `<p>`, `<div>`, `<h1>`-`<h4>` tags.
- Detects chapters using keywords like "chapter", "part", "परिच्छेद", or "खण्ड".
- Detects sections via "Section X" or "दफा X" prefixes.
- Groups text under the current chapter/section and returns a list of `StatuteChunk`s.

---

## 4. Database schema — every table

Tables are created by Docker init scripts + the `migrate_auth.sql` run on startup. pgvector extension is required.

### `users`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | auto-generated |
| name | TEXT | |
| email | TEXT UNIQUE | |
| password_hash | TEXT | bcrypt hash, null for Google users |
| role | TEXT | CHECK: 'citizen' or 'lawyer' |
| google_id | TEXT UNIQUE | null for email users |
| avatar_url | TEXT | from Google profile pic |

### `chat_sessions`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| user_id | UUID FK → users | |
| stage | TEXT | 'gathering' or 'drafted' |
| created_at | TIMESTAMPTZ | default now() |

### `chat_messages`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| session_id | UUID FK → chat_sessions | |
| role | TEXT | 'user' or 'assistant' |
| content | TEXT | |
| created_at | TIMESTAMPTZ | default now() |

### `compliance_incidents`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| session_id | UUID FK → chat_sessions | |
| unstructured_log | TEXT | all user messages concatenated |
| breached_rights | JSONB | list of strings |
| incident_date | TIMESTAMPTZ | |
| remaining_hadh_myad_days | INT | |
| urgency | TEXT | 'Low' / 'Medium' / 'High' / 'Critical' |
| created_at | TIMESTAMPTZ | |

### `legal_applications`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| incident_id | UUID FK → compliance_incidents | |
| target_authority | TEXT | in Nepali |
| subject_heading | TEXT | in Nepali |
| prayer_body | TEXT | in Nepali |
| remedy_demanded | TEXT | in Nepali |
| signatory_placeholder | TEXT | template with blank lines |

### `nkp_precedents`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| nkp_index | TEXT UNIQUE | e.g. "NKP 2079 – Decision No. 9812" |
| judicial_doctrine | TEXT | LLM-extracted principle |
| actionable_recommendation | TEXT | LLM-extracted advice |
| statute_source | TEXT | e.g. "Labor Act, 2074" |
| embedding | vector(768) | Ollama nomic-embed-text embedding of judicial_doctrine |

### `nepal_statutes`
| Column | Type | Notes |
|--------|------|-------|
| id | SERIAL PK | |
| act_title | TEXT | e.g. "Labour Act 2074" |
| chapter_title | TEXT | e.g. "Chapter 8 - Labour Relations" |
| section_number | TEXT | e.g. "Section 144: Notice To Be Given" |
| text_content | TEXT | Full section text (max 4000 chars for embedding) |
| embedding | vector(768) | Ollama nomic-embed-text embedding |
| UNIQUE | (act_title, section_number) | Idempotent inserts via ON CONFLICT DO NOTHING |

HNSW index: `CREATE INDEX USING hnsw (embedding vector_cosine_ops)` — same cosine distance search as NKP table.

### `document_audits`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| user_id | UUID FK → users | |
| filename | TEXT | |
| result | JSONB | full `DocumentComplianceStatus` serialized |
| created_at | TIMESTAMPTZ | |

---

## 5. All API endpoints

### Auth — `/api/v1/auth`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/register` | None | Email/password registration. Role must be 'citizen' or 'lawyer'. Returns JWT + user. |
| POST | `/login` | None | Email/password login. Returns JWT + user. |
| POST | `/google` | None | Google Sign-In with `id_token` from frontend. Upserts user, returns JWT + user. |
| GET | `/me` | Bearer JWT | Returns current user profile decoded from token. |

### Legal — `/api/v1/legal`

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/analyze-document` | Bearer JWT | Upload file (multipart), extract text, run doc analyzer, save audit, return `DocumentComplianceStatus`. |
| POST | `/chat` | Bearer JWT | Non-streaming chat. Returns full `ChatResponse` including incident + pleading if triage fired. |
| POST | `/chat/stream` | Bearer JWT | SSE streaming chat. Streams tokens then fires a `done` event with full triage data if applicable. |
| GET | `/chat/sessions` | Bearer JWT | Lists user's 30 most recent sessions with title + stage. |
| GET | `/chat/{session_id}/history` | Bearer JWT | Returns all messages in a session. Lawyers can see any session; citizens only their own. |
| POST | `/chat/{session_id}/summary` | Bearer JWT (lawyer only) | Returns full session summary with incident + pleading data. Restricted to `role='lawyer'`. |
| POST | `/ingest/statutes` | Bearer JWT | Triggers background re-scrape of Nepal statutes from the scraper. Returns 202 immediately. |

### System
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | None | Returns status, project name, version, timezone. |

**Important ordering note:** `GET /chat/sessions` is declared **before** `GET /chat/{session_id}/history` in the router. This matters because FastAPI matches routes top-to-bottom — if `{session_id}` came first, the literal string "sessions" would be captured as a UUID parameter and fail.

---

## 6. Where each LLM is called and why

### Groq — `llama-3.3-70b-versatile`

| Where | Method | Purpose | Temp |
|-------|--------|---------|------|
| `ChatService.execute()` | `generate_chat_response()` | General conversation + intake | 0.7 |
| `ChatService.execute_stream()` | `generate_chat_stream()` | Same, but streaming | 0.7 |
| `IncidentTriageService.execute()` | `generate_structured_output(schema=ExtractedRights)` | Extract breached rights, incident date offset, statutory limit | 0.1 |
| `IncidentTriageService.generate_pleading()` | `generate_structured_output(schema=LegalApplication)` | Draft formal Nepali court document | 0.1 |
| `DocumentAnalyzerService.execute()` | `generate_structured_output(schema=DocumentComplianceStatus)` | Full document compliance audit | 0.1 |
| `PrecedentIngestionService.run()` | `generate_structured_output(schema=NKPExtraction)` | Extract doctrine + recommendation + statute from case text | 0.1 |

Groq is used for all LLM calls. Temperature 0.1 for structured/deterministic outputs, 0.7 for conversational chat.

### Ollama — `nomic-embed-text` (local, no quota, no cost)

| Where | Method | Purpose |
|-------|--------|---------|
| `PostgresVectorAdapter._embed()` | `POST localhost:11434/api/embeddings` | Core embedding method — 768-dim vector |
| `generate_embedding()` | Calls `_embed()` | Query vector for NKP precedent search |
| `generate_statute_embedding()` | Calls `_embed()` | Query vector for statute search (same model = same vector space) |
| `ensure_embeddings()` | Calls `_embed()` | Backfill NKP precedent embeddings |
| `ensure_statute_embeddings()` | Calls `_embed()` | Backfill statute section embeddings, truncates to 4000 chars |

Both tables use the same Ollama model so one query vector searches both correctly. Ollama runs locally — `ollama serve` must be running before the backend starts.

### Gemini — `gemini-2.5-flash` (`GeminiAdapter` — available, not active)
`GeminiAdapter` exists as an alternative LLM backend but is not wired into the current request path. Gemini is **no longer used for embeddings** — switched to Ollama to eliminate the 1000/day free tier quota limit.

---

## 7. Embedding pipeline — how it works exactly

**Model:** Ollama `nomic-embed-text` (local, no quota, no API cost)
**Dimensions:** 768
**Output:** A Python `list[float]` of length 768
**Stored as:** PostgreSQL `vector(768)` column via pgvector
**Transport:** `POST http://localhost:11434/api/embeddings` via `httpx`
**Requires:** `ollama serve` running on the developer's machine before the backend starts

Previously the system used Google's `gemini-embedding-001` (also 768-dim) via the `google-genai` SDK, which had a 1,000 requests/day free-tier quota limit. Switching to Ollama eliminated the quota entirely and removed the `GEMINI_API_KEY` dependency from `postgres_vector_adapter.py`.

### Core private method — `_embed()`
All embedding calls funnel through a single private method:
```python
async def _embed(self, text: str) -> List[float]:
    response = await self.http_client.post(
        "http://localhost:11434/api/embeddings",
        json={"model": "nomic-embed-text", "prompt": text}
    )
    return response.json()["embedding"]   # list[float], length 768
```
`generate_embedding()` and `generate_statute_embedding()` are both thin wrappers that call `_embed()`. This means both NKP precedents and statute sections use exactly the same model and produce vectors in the same semantic space.

### NKP precedent embedding (offline, on ingestion)
```
Supreme Court case text (raw Nepali HTML)
    ↓ NKPScraperAdapter.fetch_cases()
RawCase(nkp_index, case_text, statute_source="")
    ↓ PrecedentIngestionService — LLM call (Groq llama-3.3-70b)
NKPExtraction(judicial_doctrine, actionable_recommendation, statute_source)
    ↓ INSERT into nkp_precedents (embedding = NULL initially)
    ↓ ensure_embeddings() — iterates rows where embedding IS NULL
    ↓ PostgresVectorAdapter._embed(judicial_doctrine)
    ↓ POST localhost:11434/api/embeddings — nomic-embed-text
    ↓ UPDATE nkp_precedents SET embedding = $1 WHERE id = $2
```

### Statute section embedding (via scraper or manual curation)
```
lawcommission.gov.np/en HTML (parsed via heuristics)
    ↓ NLCScraperAdapter.parse_act_html()
List[StatuteChunk(act_title, chapter_title, section_number, text_content)]
    ↓ INSERT into nepal_statutes ON CONFLICT DO NOTHING
    ↓ ensure_statute_embeddings() — iterates WHERE embedding IS NULL
    ↓ PostgresVectorAdapter._embed(text_content[:4000])  ← truncate oversized sections
    ↓ UPDATE nepal_statutes SET embedding = $1 WHERE id = $2
```

### Query-time embedding (real-time, per triage)
```
Full conversational log (user + assistant messages)
    ↓ PostgresVectorAdapter.generate_embedding(log)  ← single Ollama call
    ↓ query_vector: list[float] length 768
    ↓ asyncio.gather():
       ├── ORDER BY nkp_precedents.embedding <=> query_vector LIMIT 3
       └── ORDER BY nepal_statutes.embedding <=> query_vector LIMIT 8
    ↓ Returns top NKP precedents + top statute sections simultaneously
```

### The `<=>` operator
pgvector's **cosine distance** operator. Lower = more similar. `ORDER BY embedding <=> $1` returns closest vectors first. HNSW index makes this fast even across 1,647 statute sections.

### Why a single model for both tables?
Using the same model (`nomic-embed-text`) for both ingestion and query ensures vectors are in the same semantic space. A query vector produced by Ollama can be compared directly against embeddings stored by Ollama in both tables — one call at query time searches both correctly. If two different models were used (e.g. Gemini for NKP and Ollama for statutes), a single query vector could not meaningfully compare against both tables, requiring two separate embedding calls.

---

## 8. RAG pipeline — end to end

RAG = Retrieval-Augmented Generation. Instead of asking the LLM to generate answers from training data alone, you first **retrieve** relevant documents from your own database, then inject them into the prompt as context.

NyayaHub has **two RAG indexes** searched in parallel at triage time:
- `nkp_precedents` — 25 Supreme Court decisions (judicial doctrine + recommendation)
- `nepal_statutes` — 1,647 statute sections from 12 Acts (act title + chapter + section text)

Both tables use `nomic-embed-text` embeddings, so one query vector searches both.

### Full flow for a citizen grievance
```
1. Citizen: "My employer fired me without notice last Tuesday"

2. ChatService.execute_stream():
   → save user message
   → load last 10 messages as history
   → stream reply from Groq (LEGAL_CHAT_SYSTEM_PROMPT)
   → Groq asks clarifying questions across multiple turns

3. Eventually Groq emits [READY_TO_TRIAGE] in a reply
   → ChatService detects sentinel in full_reply string
   → Builds full_log from ALL messages (user + assistant):
       "\n".join(f"{'User' if msg.role=='user' else 'Assistant'}: {msg.content}"
                 for msg in history)

4. IncidentTriageService.execute(full_log):
   → Step 1: generate_embedding(full_log)            ← single Ollama call
   → Step 2: asyncio.gather() — both DB searches in parallel:
       ├── cosine search → top 3 NKP precedents      ← nkp_precedents table
       └── cosine search → top 8 statute sections    ← nepal_statutes table
   → Step 3: generate_structured_output(             ← Groq API call
               schema=ExtractedRights,
               user_content=full_log + statute_context)
     → Returns: {
         "breached_rights": ["Labor Act 2074, Section 25(1): Termination without notice", ...],
         "incident_days_ago": 6,
         "statutory_limit_days": 35
       }
   → Step 4: incident_date = datetime.now() - timedelta(days=6)
   → Step 5: HadhMyadEngine.calculate_remaining_days(incident_date, 35)
     → Returns: (29, UrgencyLevel.HIGH)

5. Assembles ComplianceIncident object (includes matched_statutes list)
   → save_incident() to postgres

6. IncidentTriageService.generate_pleading(incident):
   → generate_structured_output(schema=LegalApplication, user_content=incident.model_dump_json())
   → Returns Nepali court document with correct authority (जिल्ला श्रम कार्यालय)
   → save_legal_application() to postgres

7. Yields "done" SSE event with full incident + pleading JSON
```

### How statute context is injected into the triage prompt
Retrieved statute sections are formatted as reference blocks and appended to the triage system prompt:
```
[Labour Act 2074 — Section 144: Notice To Be Given]
An employer shall give a thirty-day advance notice or pay thirty days' wages in lieu...

[Labour Act 2074 — Section 145: Compensation on Termination]
...
```
The triage LLM uses these blocks to cite exact section numbers in `breached_rights`. For Acts not covered by the RAG index (e.g. Muluki Criminal Code 2074, Domestic Violence Act 2066, Electronic Transactions Act 2063), the triage prompt explicitly instructs the LLM to use its parametric knowledge as a fallback.

### Chat RAG injection (section references only)
The chat system prompt also receives statute context, but in a condensed form — only the section reference line, not the full text:
```
- Labour Act 2074, Section 144
- Labour Act 2074, Section 145
```
This keeps the chat system prompt clean and avoids injecting up to 12,000 characters of statute text on every turn.

### Why the precedents are in the context but not explicitly injected into the pleading
The `matched_precedents` are stored in the `ComplianceIncident` object but are NOT injected into the pleading drafter prompt. They are returned to the frontend where they are displayed alongside the court document. The court document prompt only needs incident facts — not precedents.

---

## 9. NKP scraping — how it works exactly

**Target:** `https://nkp.gov.np` — Nepal Kanoon Patrika, the official Supreme Court publication

### How the scraper finds cases
1. Fetches the homepage HTML
2. Finds all `<a href="...">` tags where the href contains `"full_detail"`
3. Extracts numeric IDs from those URLs (e.g. `/full_detail/9812` → `9812`)
4. Takes the **maximum ID** as the starting point
5. Counts downward: fetches `/full_detail/9812`, `/full_detail/9811`, etc.
6. Skips 404s, stops when `limit` cases are collected

### How case detail pages are parsed
```html
<h1 class="post-title">NKP 2079 – Decision No. 9812</h1>
<div id="faisala_detail ">  <!-- note: trailing space in id attribute -->
    ... full Nepali case text ...
</div>
```
The `id="faisala_detail "` attribute has a trailing space on the live site. The scraper uses `re.compile(r"faisala_detail")` to match it regardless of whitespace.

### Rate limiting
`time.sleep(0.5)` between each request — basic politeness to avoid being blocked.

### What happens to raw case text
- Stored in `RawCase.case_text` (not persisted to DB — it's just an in-memory model)
- First 3000 characters are sent to the LLM for extraction (full text is usually too long)
- Only the extracted fields (`judicial_doctrine`, `actionable_recommendation`, `statute_source`) are stored in `nkp_precedents`

---

## 10. Streaming API — how SSE works

**SSE = Server-Sent Events.** A standard HTTP protocol where the server keeps a connection open and pushes events to the client as they happen.

### Server side (`http_routes.py`)
```python
@router.post("/chat/stream")
async def chat_stream(...):
    async def event_generator():
        async for event in service.execute_stream(...):
            yield f"data: {json.dumps(event)}\n\n"  # SSE format: "data: ...\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
```

`X-Accel-Buffering: no` tells Nginx (if present) not to buffer the response.

### Event types yielded
| type | When | Contains |
|------|------|---------|
| `token` | Each text chunk from Groq stream | `{"type": "token", "content": "some text"}` |
| `done` (gathering) | Conversation continues | `{"type": "done", "session_id": "...", "stage": "gathering"}` |
| `done` (drafted) | Triage completed | `{"type": "done", "session_id": "...", "stage": "drafted", "incident": {...}, "pleading": {...}}` |
| `error` | Any exception | `{"type": "error", "detail": "message"}` |

### Client side (React)
The frontend opens a `fetch()` to the `/chat/stream` endpoint, reads the response body as a stream, parses each `data: {...}\n\n` line, and updates the UI — appending tokens as they arrive, then rendering the full incident card when `type=done` arrives.

### Groq streaming under the hood
```python
stream = await self.client.chat.completions.create(..., stream=True)
async for chunk in stream:
    content = chunk.choices[0].delta.content  # partial token
    if content:
        yield content
```
Each `chunk.choices[0].delta.content` is a small string fragment (often 1-4 tokens). The service accumulates them into `full_reply` and checks for the sentinel only after the stream is complete.

---

## 11. Authentication — JWT and Google OAuth

### Email/password flow
1. `POST /auth/register` — hashes password with bcrypt, inserts user, returns JWT
2. `POST /auth/login` — fetches user by email, `bcrypt.checkpw()`, returns JWT
3. JWT payload: `{sub: user_id, role, name, email, exp}`
4. Every protected route: `Depends(get_current_user)` → reads `Authorization: Bearer` header → `verify_token()` → returns `UserInToken`

### Google OAuth flow
1. Frontend handles Google Sign-In and gets an `id_token` from Google
2. Frontend sends `POST /auth/google` with `{id_token: "..."}`
3. Backend verifies the token using `google.oauth2.id_token.verify_oauth2_token()` against `GOOGLE_CLIENT_ID`
4. Extracts `sub` (Google's unique user ID), `email`, `name`, `picture`
5. `upsert_google_user()` — `INSERT ... ON CONFLICT (google_id) DO UPDATE` — idempotent
6. Returns same JWT format as email login

### Role-based access
- Roles: `citizen` or `lawyer`
- Role is encoded in the JWT at registration time
- `require_role("lawyer")` is a FastAPI dependency factory:
  ```python
  def require_role(role: str):
      def _check(current_user = Depends(get_current_user)):
          if current_user.role != role:
              raise HTTPException(403, ...)
          return current_user
      return _check
  ```
- Used on `POST /chat/{session_id}/summary` — only lawyers can access this
- `GET /chat/{session_id}/history` — citizens can only see their own sessions; lawyers can see all

---

## 12. The TRIAGE_SENTINEL pattern

The sentinel is `"[READY_TO_TRIAGE]"` — a literal string the chat LLM is instructed to output when it has collected enough information.

### Why a sentinel instead of a separate classifier call?
It saves one LLM call. Rather than: (1) chat response, then (2) "should I triage now?" classification, the chat LLM does both in one response. It outputs the sentinel on line 1, then the human-readable reply on line 2+.

### The system prompt instruction
```
Once you have all three details, output the exact signal below on its own line first,
then write your reassuring message on the next line:

[READY_TO_TRIAGE]
I have all the details I need. I am now preparing your formal case documentation.
```

### How ChatService handles it
```python
if TRIAGE_SENTINEL in full_reply:
    clean_reply = full_reply.replace(TRIAGE_SENTINEL, "").strip()
    # run triage...
```
The sentinel is stripped before saving or returning the reply to the user — the user never sees `[READY_TO_TRIAGE]`.

---

## 13. Hadh-Myad calculation — deterministic rule engine + dynamic extraction

**Hadh-Myad** (हाद म्याद) is the Nepalese legal term for statute of limitations — the deadline to file a legal claim.

### The engine
Located in `src/domain/models/rules.py`. Pure Python — no LLM, no database. Given:
- `incident_date`: when the breach occurred (now extracted from conversation by LLM)
- `statutory_limit_days`: the applicable limit for this case type (now extracted by LLM)

It calculates:
```
elapsed_days = (now - incident_date).days
remaining_days = statutory_limit_days - elapsed_days
```

Maps to urgency:
```
0 or negative  → LOW (expired)
≤ 7 days       → CRITICAL
≤ 30 days      → HIGH
≤ 60 days      → MEDIUM
> 60 days      → LOW
```

### Dynamic extraction — no longer hardcoded
Previously, `statutory_limit_days` was hardcoded to 90 for all cases. This was inaccurate — Nepal law has different filing windows depending on the violation type. The system now uses the triage LLM to extract both values from the conversation:

`ExtractedRights` now has three fields:
- `breached_rights: List[str]` — the violated statutory rights
- `incident_days_ago: int` — how many days ago the incident occurred ("yesterday" = 1, "last week" = 7)
- `statutory_limit_days: int` — the correct Hadh-Myad limit for this case type

The triage service reconstructs the incident date from the extraction:
```python
incident_date = datetime.now(timezone.utc) - timedelta(days=extracted.incident_days_ago)
```

### Known statutory limits by case type
The triage LLM is instructed to apply these Nepal law limits:
| Case type | Statutory limit |
|-----------|----------------|
| Labour Act violations | 35 days |
| Contract breaches | 90 days |
| Criminal offences (assault, hurt, etc.) | 35 days |
| Property disputes | 365 days |

### Why keep the calculation itself deterministic?
Legal deadlines must be exact — this is the wrong place for LLM judgment. Once the LLM has extracted `incident_days_ago` and `statutory_limit_days`, the arithmetic is done by `HadhMyadEngine` with no ambiguity. A missed deadline permanently bars the claim. Pure rule logic is auditable and verifiable. The LLM's role is limited to understanding natural language time expressions ("last Tuesday", "three weeks ago") and identifying the correct legal category.

---

## 14. Document analyzer pipeline

```
POST /analyze-document (multipart file upload)
    ↓ DocumentProcessingService.extract_text(file_bytes, filename)
      → .txt: decode UTF-8
      → .pdf: PyMuPDF text extraction; OCR for scanned pages
      → .docx: python-docx paragraph + table walk
      → images: PIL + Tesseract OCR (nep+eng)
    ↓ DocumentAnalyzerService.execute(raw_text)
      → GroqAdapter.generate_structured_output(
           system_instruction=DOCUMENT_AUDITOR_SYSTEM_PROMPT,
           user_content=f"Document Text to Audit:\n{raw_text}",
           schema=DocumentComplianceStatus
         )
    ↓ PostgresStorageAdapter.save_document_audit(user_id, filename, report)
    ↓ Return DocumentComplianceStatus as JSON response
```

### What the LLM extracts
The `DOCUMENT_AUDITOR_SYSTEM_PROMPT` instructs the LLM to return a JSON with 9 top-level keys:
- `classification` — document type, legal form, enforceability, justification
- `validity` — enforceability status and reasoning
- `summary` — parties, subject matter, obligations, financials, dates
- `key_data` — execution date, signatures, witnesses, guarantors, monetary amounts
- `audit` — compound interest flag, interest threshold breach, missing elements, compliance issues
- `plain_language` — "Sign as-is" / "Sign with amendments" / "Do not sign" + reasoning
- `red_flags` — array of `{severity, description, consequence, corrective_action}`
- `party_impacts` — per-party risk analysis
- `remediation` — ordered list of steps to fix issues

### OCR detail
Tesseract flags:
- `--oem 3` — use LSTM neural network engine (most accurate)
- `--psm 6` — assume a single uniform block of text
- `lang="nep+eng"` — bilingual: Devanagari Nepali + English

For PDFs with mixed digital and scanned pages: `OCR_THRESHOLD = 20` chars. If a PDF page has fewer than 20 characters of extractable text, it is treated as a scanned image and OCR'd.

---

## 15. Domain models — every model explained

### `UrgencyLevel` (enum)
`LOW | MEDIUM | HIGH | CRITICAL` — all are `str` enums so they serialize to their string values directly in JSON.

### `DocumentType` (enum)
`KARAR | SAHARITAMA | BHARPAI | UNKNOWN` — Nepali legal document classifications. `KARAR` = binding contract, `SAHARITAMA` = MOU, `BHARPAI` = receipt.

### `ExtractedRights`
What the LLM returns for step 3 of triage. Three fields:
- `breached_rights: List[str]` — the violated statutory rights (minimum 3–5, including constitutional angle)
- `incident_days_ago: int` — how many days ago the incident occurred, extracted from the conversation ("yesterday" = 1, "last week" = 7)
- `statutory_limit_days: int` — the correct Hadh-Myad limit for this case type (Labour=35, Contract=90, Criminal=35, Property=365)

Has a `field_validator` that handles the case where the LLM returns a list of dicts `[{"right": "..."}]` instead of strings — it flattens them.

### `StatuteChunk`
One statute section returned from the `nepal_statutes` vector search:
- `act_title` — e.g. "Labour Act 2074"
- `chapter_title` — e.g. "Chapter 8 - Labour Relations"
- `section_number` — e.g. "Section 144: Notice To Be Given"
- `text_content` — full section text (up to 4,000 chars)

### `MatchedPrecedent`
One Supreme Court case returned from vector search:
- `nkp_index` — the case ID/title
- `judicial_doctrine` — the legal principle (Pratipadit Siddhanta)
- `actionable_recommendation` — what a citizen should do
- `statute_source` — which statute was interpreted (optional)

### `ComplianceIncident`
The assembled output of the full triage pipeline. Contains the log, breached rights, incident date (reconstructed from `incident_days_ago`), Hadh-Myad days, urgency, matched precedents list, and `matched_statutes: List[StatuteChunk]` — the statute sections retrieved from the RAG index.

### `LegalApplication`
The court document. All text fields (`target_authority`, `subject_heading`, `prayer_body`, `remedy_demanded`) are expected to be in formal Nepali Unicode. `signatory_placeholder` has a default template with blank lines for name/signature/date/contact.

### `ChatMessage`
`{role: "user" | "assistant", content: str}` — the basic unit of conversation history.

### `ChatResponse`
What the `/chat` and `/chat/stream` endpoints return:
- `session_id` — UUID for the conversation
- `reply` — the assistant's text response
- `stage` — `"gathering"` or `"drafted"`
- `incident` — present only when `stage="drafted"`
- `pleading` — present only when `stage="drafted"`

### `DocumentComplianceStatus`
The document analyzer output. Contains 9 nested Pydantic models (ClassificationBlock, ValidityBlock, ExecutiveSummary, KeyDataBlock, LegalAuditBlock, PlainLanguageBlock, List[RedFlag], List[dict] party_impacts, RemediationBlock). Several fields have `field_validator` with `mode="before"` to handle LLMs returning dicts where strings are expected — `_coerce_to_str()` helper flattens them.

### `RawCase` and `NKPExtraction`
`RawCase` — what the scraper produces: `nkp_index`, `case_text`, `statute_source`.  
`NKPExtraction` — what the LLM extracts from the case: `judicial_doctrine`, `actionable_recommendation`, `statute_source`.

### `UserInToken`, `UserOut`, `AuthResponse`
`UserInToken` — what lives in the JWT payload and is available on every protected route via `current_user`.  
`UserOut` — safe user profile for API responses (no password_hash).  
`AuthResponse` — login/register response: access_token + user.

---

## 16. Libraries — what each one does

| Library | Version | What it does here |
|---------|---------|-----------------|
| `fastapi` | ≥0.136.1 | Web framework. Async route handlers, dependency injection, automatic OpenAPI docs, Pydantic response models. |
| `uvicorn` | ≥0.47.0 | ASGI server that runs the FastAPI app. `--reload` for dev. |
| `asyncpg` | ≥0.30.0 | Low-level async PostgreSQL client. Much faster than psycopg2/SQLAlchemy for high-concurrency. No ORM — raw SQL. |
| `pgvector` | ≥0.3.6 | PostgreSQL extension Python binding. `register_vector(conn)` teaches asyncpg to serialize/deserialize `vector(768)` columns as Python lists. |
| `pydantic-settings` | ≥2.14.1 | `BaseSettings` reads config from `.env` file and environment variables automatically. |
| `groq` | ≥0.9.0 | Official Groq Python SDK. `AsyncGroq` client for async chat completions. Supports streaming. |
| `httpx` | ≥0.27.0 | Async HTTP client. Used by `postgres_vector_adapter.py` to call the Ollama embedding API (`POST localhost:11434/api/embeddings`). Replaced the `google-genai` SDK dependency for embeddings. |
| `google-genai` | ≥2.4.0 | Google's newer GenAI SDK. Used **only** for the optional `GeminiAdapter` LLM backend. No longer used for embeddings — that responsibility moved to Ollama via `httpx`. |
| `google-auth` | ≥2.29.0 | Verifies Google OAuth2 id_tokens for Google Sign-In. |
| `python-jose[cryptography]` | ≥3.3.0 | JWT encoding/decoding. `jose.jwt.encode()` and `jose.jwt.decode()`. Algorithm: HS256. |
| `bcrypt` | ≥4.0.0 | Password hashing. `bcrypt.hashpw()` with salt, `bcrypt.checkpw()` for verification. |
| `beautifulsoup4` | ≥4.14.3 | HTML parsing for the NKP scraper. `BeautifulSoup(html, "html.parser")` then `.find()`, `.find_all()`, `.get_text()`. |
| `requests` | ≥2.34.2 | Synchronous HTTP for the scraper. Not async because the ingestion pipeline runs offline. |
| `pymupdf` | ≥1.24.0 | PDF processing library (imported as `fitz`). Extracts text per page, renders pages to pixmaps for OCR fallback. |
| `python-docx` | ≥1.1.2 | Reads `.docx` files. Walks `document.paragraphs` and `document.tables`. |
| `pytesseract` | ≥0.3.13 | Python wrapper for Google Tesseract OCR engine. Must have Tesseract binary installed on the system with Nepali language pack. |
| `Pillow` | ≥11.0.0 | Image processing. Opens images, converts to grayscale (`convert("L")`), enhances contrast, feeds to Tesseract. |
| `python-multipart` | ≥0.0.29 | Required by FastAPI to parse `multipart/form-data` requests (file uploads). Without this, `File(...)` in route handlers doesn't work. |
| `colorlog` | ≥6.10.1 | Colored terminal logging output. Used in `logging_config.py`. |

### Runtime dependency — Ollama
Ollama is not a Python package — it is a local model runtime that must be installed and running separately. The backend calls it via HTTP. Before starting the backend:
1. Install Ollama from [ollama.com](https://ollama.com)
2. Run `ollama pull nomic-embed-text` to download the model
3. Run `ollama serve` (or it starts automatically on install)

`GEMINI_API_KEY` is no longer required in `.env` for embeddings. It is only needed if `GeminiAdapter` is activated as the LLM backend.

### Dev dependencies
| Library | What it does |
|---------|-------------|
| `pytest` | Test runner |
| `pytest-asyncio` | Enables `async def test_*` functions. `asyncio_mode = "auto"` in pyproject.toml — no need to decorate every test. |
| `httpx` | Also a production dependency (see above). In tests, used by FastAPI's `TestClient` for integration testing. |
| `ruff` | Fast Python linter (replaces flake8 + isort). |

---

## 17. Key terms and vocabulary

| Term | Meaning |
|------|---------|
| **Hadh-Myad** | Statute of limitations in Nepalese law — the deadline to file a legal claim. Miss it and the right is permanently barred. |
| **NKP** | Nepal Kanoon Patrika (नेपाल कानून पत्रिका) — official Supreme Court publication, the source of precedents. |
| **Pratipadit Siddhanta** | "Established principle" — the legal doctrine the Supreme Court laid down in a decision. Equivalent to the ratio decidendi. |
| **Nivedan / Jaheri Darkhast** | Formal Nepali legal application letter submitted to government offices, police, or courts. |
| **RAG** | Retrieval-Augmented Generation. Retrieve real documents from a database, inject them as context into the LLM prompt. Reduces hallucination. |
| **pgvector** | PostgreSQL extension that adds a `vector` data type and approximate nearest-neighbor operators like `<=>`. |
| **HNSW** | Hierarchical Navigable Small World — the index algorithm used by pgvector for fast approximate nearest-neighbor search. Trades small accuracy loss for much faster query time vs. exact search. |
| **Cosine distance** | Measures the angle between two vectors. Value 0 = identical direction, 1 = orthogonal, 2 = opposite. Lower = more similar in semantic meaning. |
| **SSE** | Server-Sent Events. HTTP-based push protocol where the server streams `data: ...\n\n` frames to a kept-open connection. |
| **Hexagonal architecture** | Also "Ports and Adapters." Business logic depends on abstract interfaces (ports), not concrete implementations (adapters). Swap adapters without touching core logic. |
| **Dependency injection** | FastAPI's `Depends()` mechanism. Services receive their dependencies (adapters) through function parameters at request time, not through global imports. |
| **TRIAGE_SENTINEL** | The string `[READY_TO_TRIAGE]` — a control signal the LLM embeds in its reply to trigger the backend triage pipeline. |
| **field_validator** | Pydantic v2 decorator for transforming field values before validation. Used here to flatten LLM-returned dicts to strings. `mode="before"` means the transform runs before type checking. |
| **Embedding** | A fixed-length vector of floats representing the semantic meaning of text. Similar texts produce vectors with smaller cosine distance. |
| **asyncpg** | Low-level async PostgreSQL driver for Python. Faster than SQLAlchemy because it doesn't use an ORM layer — just raw prepared statements. |
| **Muluki Criminal Code 2074** | Nepal's criminal code (मुलुकी फौजदारी संहिता, २०७४). Governs assault (S.224), hurt (S.225), grievous hurt (S.226), intimidation (S.227), rape (S.219), cheating (S.340), wrongful confinement (S.228). 7 key sections manually curated in `nepal_statutes`. |
| **Domestic Violence Act 2066** | Nepal's domestic violence law. 5 key sections manually curated in `nepal_statutes`. Not available on lawcommission.gov.np. |
| **Electronic Transactions Act 2063** | Nepal's cybercrime law. 2 key sections manually curated in `nepal_statutes`. |
| **Human Trafficking Act 2064** | Nepal's anti-trafficking law. 2 key sections manually curated in `nepal_statutes`. |
| **Consumer Protection Act 2075** | Nepal's consumer rights law. 2 key sections manually curated in `nepal_statutes`. |
| **Labor Act 2074** | Nepal's primary labor law, enacted 2074 BS (2017 AD). Governs employment, termination, wages. 184 sections scraped from lawcommission.gov.np. Hadh-Myad: 35 days. |
| **Contract Act 2056** | Nepal's contract law, enacted 2056 BS (2000 AD). Governs formation and enforcement of contracts. 90 sections scraped. Hadh-Myad: 90 days. |
| **Statute RAG** | The `nepal_statutes` table and its associated vector index. 1,647 sections from 12 Acts, embedded with Ollama `nomic-embed-text`. Searched at triage time alongside NKP precedents using the same query vector. |
| **Parametric fallback** | When the statute RAG does not return a relevant section for a given Act (e.g. Muluki Criminal Code, Domestic Violence Act, ETA), the triage LLM prompt instructs the model to use its trained knowledge of those Acts as a fallback. This bridges the gap between scraped coverage and full legal coverage. |
| **StatuteChunk** | Domain model for one statute section. Fields: `act_title`, `chapter_title`, `section_number`, `text_content`. Stored in `nepal_statutes` and returned by the RAG query. |
| **KARAR** | Nepali word for a binding contract (करार). |
| **SAHARITAMA** | Non-binding mutual understanding / MOU. |
| **BHARPAI** | A monetary receipt (भरपाई). |
| **ON CONFLICT DO NOTHING** | PostgreSQL upsert syntax. If a row with the same unique key already exists, skip the insert silently. Used for idempotent scraping. |
| **lifespan** | FastAPI async context manager for startup/shutdown logic. Replaces the older `@app.on_event("startup")` pattern. |

---

## 18. Frontend — surface overview

The frontend is a single-page React + TypeScript application built with Vite. Located in `/Users/aakritiguragain/Documents/nyayahub_projects/frontend/`.

### Key files
- `src/App.tsx` — the **entire frontend** lives in one file. It contains all components, state, API calls, and styling. No component library (no MUI, no Chakra) — all styles are inline `style={}` objects.
- `index.html` — Vite entry point
- `dist/` — production build output

### State managed in App.tsx
- Light/dark theme toggle (two complete color token objects)
- Auth state (token, user object)
- Current view (chat vs. document analyzer)
- Session list, active session
- Chat messages, streaming state
- Document analyzer results

### API communication
- Chat uses `fetch()` with a `ReadableStream` reader to consume SSE tokens
- Auth and document upload use standard `fetch()` with `Authorization: Bearer` header
- Sessions list is fetched on login from `GET /api/v1/legal/chat/sessions`

### Notable patterns
- The theme system is two objects (`LIGHT_THEME`, `DARK_THEME`) with identical keys — the active one is passed as prop `t` everywhere
- `TRIAGE_SENTINEL` is detected client-side too — when the SSE `done` event arrives with `stage="drafted"`, the incident card and court document panel are rendered

---

## 19. Expected questions with answers

**Q: What model does the system use?**  
A: Groq's `llama-3.3-70b-versatile` for all chat and structured extraction. Ollama's `nomic-embed-text` (local, 768-dim) for all embeddings — called via `POST localhost:11434/api/embeddings` using `httpx`. Google's `gemini-2.5-flash` is available as an alternative LLM via `GeminiAdapter` but is not wired into the active request path. Gemini is no longer used for embeddings.

**Q: What is RAG and how is it used here?**  
A: RAG stands for Retrieval-Augmented Generation. The system has two RAG indexes. First: 25 Supreme Court decisions scraped from nkp.gov.np, with the judicial doctrine extracted and embedded using Ollama `nomic-embed-text`. Second: 1,647 statute sections from 12 Nepal Acts, scraped from lawcommission.gov.np or nepallaws.com, or manually curated, also embedded with the same Ollama model. When a user describes an incident, a single query vector searches both tables in parallel using cosine distance. The top 3 precedents are returned to the user for display, and the top 8 statute sections are injected as context into the triage LLM prompt.

**Q: Why pgvector instead of Pinecone or Weaviate?**  
A: We're already using PostgreSQL for all other data. pgvector is a native extension — no separate vector database to manage, no additional network hop. The HNSW index gives performance comparable to dedicated vector databases for our scale.

**Q: How does the streaming work?**  
A: The `/chat/stream` endpoint returns a `StreamingResponse` with `media_type="text/event-stream"`. As Groq streams tokens, we yield them as `data: {"type": "token", "content": "..."}` SSE frames. The full reply is accumulated, and once streaming is done, we check for the triage sentinel. If found, we run the triage pipeline and yield a final `done` event with the full incident and court document.

**Q: How is authentication handled?**  
A: JWT (HS256) with a 30-day expiry. The token encodes `user_id`, `role`, `name`, `email`. Protected routes use FastAPI's `Depends(get_current_user)` which reads the `Authorization: Bearer` header and verifies the token. For Google Sign-In, the frontend gets a Google id_token, sends it to `/auth/google`, we verify it with Google's SDK, and return our own JWT.

**Q: How does the triage know when to fire?**  
A: The chat LLM is given a system prompt that instructs it to output the literal string `[READY_TO_TRIAGE]` on its own line once it has collected 3 things: incident description, date, and parties involved. The service checks `if TRIAGE_SENTINEL in full_reply` and branches accordingly. The sentinel is stripped before sending the reply to the user.

**Q: Can lawyers see citizen conversations?**  
A: Yes. `GET /chat/{session_id}/history` checks if `current_user.role == "lawyer"` — if so, it allows access to any session regardless of owner. Citizens can only see their own sessions. The `/chat/{session_id}/summary` endpoint is restricted to lawyers only via `require_role("lawyer")`.

**Q: How many days does someone have to file?**  
A: Currently the system hardcodes 90 days for all case types (`statutory_limit_days=90` in `incident_triage.py`). This is based on a common Nepali labor law window. Expanding to different limits per case type is a future task.

**Q: What file types can the document analyzer handle?**  
A: PDF, DOCX, DOC, PNG, JPG, JPEG, TIFF, BMP, TXT. Maximum 20MB. For scanned PDFs, OCR is applied page-by-page. For images, contrast is enhanced before OCR. Tesseract runs with both Nepali and English language packs.

**Q: What is Hadh-Myad?**  
A: The Nepalese legal concept for statute of limitations — the legal deadline to file a claim. After it expires, the right to file is permanently lost. The HadhMyadEngine is a purely deterministic class (no LLM) that calculates remaining days and maps to an urgency tier.

**Q: Why is Gemini not used for chat?**  
A: Groq is faster and cheaper for conversational use cases. Gemini does not support streaming in our current adapter (`NotImplementedError`). Gemini's advantage is its native `response_schema` support for structured output and its best-in-class embedding model.

**Q: What is hexagonal architecture and why use it?**  
A: It means the core business logic (`IncidentTriageService`, `ChatService`) only imports abstract interfaces — `LLMPort`, `VectorDatabasePort`, `StoragePort`. It has no knowledge of Groq, asyncpg, or BeautifulSoup. The concrete adapters are wired at the route level via FastAPI's dependency injection. Benefit: you can unit test the service by passing in mock adapters. You can swap Groq for a different LLM without touching any service code.

**Q: How is the database pool managed?**  
A: `asyncpg.create_pool()` is called once in the `lifespan` context manager on app startup. The pool is stored in `app.state.db_pool`. Each route accesses it via `request.app.state.db_pool`. Each database operation calls `pool.acquire()` which checks out a connection from the pool and returns it after the `async with` block. Pool is closed on app shutdown via `app.state.db_pool.close()`.

**Q: Why does the Groq structured output call require the word "json" in the messages?**  
A: Groq's API enforces this when `response_format={"type": "json_object"}` is used. If neither the system message nor user message contains the word "json", Groq returns a 400 error. All structured output prompts include "Return a JSON object..." or similar.

**Q: What is `field_validator` with `mode="before"` used for?**  
A: Pydantic v2 validator that runs before type checking. Used in several models because LLMs sometimes return `{"key": "value"}` dicts instead of plain strings, or `[{"right": "..."}]` lists-of-dicts instead of lists-of-strings. The validator normalizes these to the expected type before Pydantic validates.

---

## 20. Things you must be able to explain cold

1. **The full request lifecycle for a streaming chat message** — from the frontend `fetch()` call to the SSE token delivery to the triage trigger to the court document appearing on screen.

2. **How a Supreme Court case gets into the database and how it gets found again at query time** — scraping → LLM extraction → embedding → storage → query embedding → cosine distance → top 3 results.

3. **What pgvector is and why `<=>` is cosine distance** — it's a PostgreSQL extension, `<=>` is the cosine distance operator, lower is more similar, HNSW makes it fast.

4. **What `[READY_TO_TRIAGE]` is and why it exists** — it's a sentinel the LLM outputs when it's collected enough context, so the backend knows to trigger the triage pipeline instead of making a separate classification call.

5. **The difference between `GroqAdapter` and `GeminiAdapter`** — Groq handles all chat (streaming + structured output), Gemini handles only embeddings in production. GeminiAdapter exists as an alternative but doesn't support streaming.

6. **Why the application code never imports GroqAdapter directly** — hexagonal architecture. Services depend on `LLMPort` (abstract). Adapters are injected at the route level. This makes services testable and swappable.

7. **What Hadh-Myad is and how it's calculated** — Nepal's statute of limitations. Hardcoded to 90 days. Pure deterministic logic in `HadhMyadEngine`, no LLM. Returns `(remaining_days, UrgencyLevel)`.

8. **How role-based access works** — role is encoded in the JWT at registration. `require_role("lawyer")` is a FastAPI dependency factory. Lawyers can see all chat sessions; citizens only their own.

9. **How the document analyzer works** — file upload → text extraction (PyMuPDF/python-docx/Tesseract) → LLM structured output → 9-block `DocumentComplianceStatus` → saved as JSONB in `document_audits`.

10. **What `asyncpg` is and why it's used over SQLAlchemy** — low-level async PostgreSQL driver, no ORM. Faster and simpler for this use case. Requires writing raw SQL with `$1, $2` positional parameters.

11. **What the `lifespan` context manager does** — runs on startup: creates connection pool, registers pgvector, runs migrations, backfills embeddings. Closes pool on shutdown.

12. **How OCR works for Nepali documents** — Tesseract with `lang="nep+eng"`, `--oem 3` (LSTM engine), `--psm 6` (uniform block). Triggered for images and for PDF pages with fewer than 20 characters of extractable text.

---

*Generated from source code — reflects the state of the codebase at the time of reading.*
