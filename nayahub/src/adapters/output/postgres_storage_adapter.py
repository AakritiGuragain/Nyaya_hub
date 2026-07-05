import json
from typing import List, Literal, Optional
from uuid import UUID
import asyncpg

from src.ports.output.storage_port import StoragePort
from src.domain.models.chat import ChatMessage
from src.domain.models.incident import ComplianceIncident
from src.domain.models.application import LegalApplication
from src.domain.models.document import DocumentComplianceStatus


class PostgresStorageAdapter(StoragePort):

    def __init__(self, db_pool: asyncpg.Pool):
        self.pool = db_pool

    async def create_session(self, user_id: UUID) -> UUID:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "INSERT INTO chat_sessions (user_id) VALUES ($1) RETURNING id",
                user_id
            )
        return row['id']

    async def save_message(self, session_id: UUID, role: Literal["user", "assistant"], content: str) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO chat_messages (session_id, role, content) VALUES ($1, $2, $3)",
                session_id, role, content
            )

    async def get_session_history(self, session_id: UUID, limit: Optional[int] = None) -> List[ChatMessage]:
        async with self.pool.acquire() as conn:
            if limit is None:
                rows = await conn.fetch(
                    "SELECT role, content FROM chat_messages WHERE session_id = $1 ORDER BY created_at ASC",
                    session_id
                )
            else:
                rows = await conn.fetch(
                    """
                    SELECT role, content FROM (
                        SELECT role, content, created_at
                        FROM chat_messages
                        WHERE session_id = $1
                        ORDER BY created_at DESC
                        LIMIT $2
                    ) sub
                    ORDER BY created_at ASC
                    """,
                    session_id, limit
                )
        return [ChatMessage(role=row['role'], content=row['content']) for row in rows]

    async def update_session_stage(self, session_id: UUID, stage: Literal["gathering", "drafted"]) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE chat_sessions SET stage = $1 WHERE id = $2",
                stage, session_id
            )

    async def save_incident(self, session_id: UUID, incident: ComplianceIncident) -> UUID:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO compliance_incidents
                    (session_id, unstructured_log, breached_rights, incident_date,
                     remaining_hadh_myad_days, urgency)
                VALUES ($1, $2, $3::jsonb, $4, $5, $6)
                RETURNING id
                """,
                session_id,
                incident.unstructured_log,
                json.dumps(incident.breached_rights),
                incident.incident_date,
                incident.remaining_hadh_myad_days,
                incident.urgency.value
            )
        return row['id']

    async def save_legal_application(self, incident_id: UUID, application: LegalApplication) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO legal_applications
                    (incident_id, target_authority, subject_heading, prayer_body,
                     remedy_demanded, signatory_placeholder)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                incident_id,
                application.target_authority,
                application.subject_heading,
                application.prayer_body,
                application.remedy_demanded,
                application.signatory_placeholder
            )

    async def save_document_audit(
        self,
        user_id: Optional[UUID],
        filename: str,
        result: DocumentComplianceStatus
    ) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO document_audits (user_id, filename, result)
                VALUES ($1, $2, $3::jsonb)
                """,
                user_id,
                filename,
                result.model_dump_json()
            )

    async def create_user(self, name: str, email: str, password_hash: str, role: str) -> dict:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES ($1, $2, $3, $4)
                RETURNING id, name, email, role, avatar_url
                """,
                name, email, password_hash, role,
            )
        return dict(row)

    async def get_user_by_email(self, email: str) -> Optional[dict]:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, name, email, password_hash, role, avatar_url FROM users WHERE email = $1",
                email,
            )
        return dict(row) if row else None

    async def upsert_google_user(
        self, google_id: str, email: str, name: str, avatar_url: Optional[str]
    ) -> dict:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO users (google_id, email, name, avatar_url, role)
                VALUES ($1, $2, $3, $4, 'citizen')
                ON CONFLICT (google_id) DO UPDATE
                  SET email      = EXCLUDED.email,
                      name       = EXCLUDED.name,
                      avatar_url = EXCLUDED.avatar_url
                RETURNING id, name, email, role, avatar_url
                """,
                google_id, email, name, avatar_url,
            )
        return dict(row)

    async def get_session_owner(self, session_id: UUID) -> Optional[UUID]:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT user_id FROM chat_sessions WHERE id = $1",
                session_id,
            )
        return row["user_id"] if row else None

    async def get_session_summary(self, session_id: UUID) -> Optional[dict]:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """
                SELECT
                    cs.id                        AS session_id,
                    cs.stage,
                    ci.unstructured_log,
                    ci.breached_rights,
                    ci.incident_date,
                    ci.remaining_hadh_myad_days,
                    ci.urgency,
                    la.target_authority,
                    la.subject_heading,
                    la.prayer_body,
                    la.remedy_demanded,
                    la.signatory_placeholder
                FROM chat_sessions cs
                LEFT JOIN compliance_incidents ci ON ci.session_id = cs.id
                LEFT JOIN legal_applications la ON la.incident_id = ci.id
                WHERE cs.id = $1
                ORDER BY ci.created_at DESC
                LIMIT 1
                """,
                session_id,
            )
        if row is None:
            return None
        result: dict = {
            "session_id": row["session_id"],
            "reply": "",
            "stage": row["stage"],
            "incident": None,
            "pleading": None,
        }
        if row["unstructured_log"] is not None:
            result["incident"] = {
                "unstructured_log": row["unstructured_log"],
                "breached_rights": list(row["breached_rights"]),
                "incident_date": row["incident_date"],
                "remaining_hadh_myad_days": row["remaining_hadh_myad_days"],
                "urgency": row["urgency"],
                "matched_precedents": [],
            }
        if row["target_authority"] is not None:
            result["pleading"] = {
                "target_authority": row["target_authority"],
                "subject_heading": row["subject_heading"],
                "prayer_body": row["prayer_body"],
                "remedy_demanded": row["remedy_demanded"],
                "signatory_placeholder": row["signatory_placeholder"],
            }
        return result

    async def get_user_sessions(self, user_id: UUID, limit: int = 30) -> list[dict]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT
                    cs.id,
                    cs.stage,
                    cs.created_at,
                    (
                        SELECT content FROM chat_messages
                        WHERE session_id = cs.id AND role = 'user'
                        ORDER BY created_at ASC LIMIT 1
                    ) AS title
                FROM chat_sessions cs
                WHERE cs.user_id = $1
                ORDER BY cs.created_at DESC
                LIMIT $2
                """,
                user_id,
                limit,
            )
        return [
            {
                "id": str(row["id"]),
                "stage": row["stage"],
                "created_at": row["created_at"].isoformat(),
                "title": (row["title"] or "New Chat")[:60],
            }
            for row in rows
        ]
