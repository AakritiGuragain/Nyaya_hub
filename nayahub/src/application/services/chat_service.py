from typing import AsyncGenerator, Optional
from uuid import UUID


from src.ports.output import LLMPort, VectorDatabasePort
from src.ports.output.storage_port import StoragePort
from src.application.services.incident_triage import IncidentTriageService
from src.application.prompts import LEGAL_CHAT_SYSTEM_PROMPT, TRIAGE_SENTINEL
from src.domain.models.chat import ChatMessage, ChatResponse


class ChatService:

    def __init__(
        self,
        llm_port: LLMPort,
        vector_db_port: VectorDatabasePort,
        storage_port: StoragePort,
        triage_service: IncidentTriageService
    ):
        self.llm_port = llm_port
        self.vector_db_port = vector_db_port
        self.storage_port = storage_port
        self.triage_service = triage_service

    async def execute(
        self,
        user_id: UUID,
        message: str,
        session_id: Optional[UUID] = None
    ) -> ChatResponse:
        if session_id is None:
            session_id = await self.storage_port.create_session(user_id)

        await self.storage_port.save_message(session_id, "user", message)
        history = await self.storage_port.get_session_history(session_id, limit=10)

        # RAG Injection — inject statute references (not full text) to guide the chat response
        try:
            query_embedding = await self.vector_db_port.generate_embedding(message)
            statutes = await self.vector_db_port.query_statutes(query_embedding, limit=3)
            context_str = "\n\nRelevant statutory references for this query:\n" + "\n".join(
                f"- {s.act_title}, {s.section_number}" for s in statutes
            )
            rag_prompt = LEGAL_CHAT_SYSTEM_PROMPT + context_str
        except Exception:
            rag_prompt = LEGAL_CHAT_SYSTEM_PROMPT

        reply = await self.llm_port.generate_chat_response(
            system_instruction=rag_prompt,
            history=history
        )

        if TRIAGE_SENTINEL in reply:
            clean_reply = reply.replace(TRIAGE_SENTINEL, "").strip()

            # Include full conversation (both sides) so triage LLM has context for each answer
            full_log = "\n".join(
                f"{'User' if msg.role == 'user' else 'Assistant'}: {msg.content}"
                for msg in history
            )
            incident = await self.triage_service.execute(
                conversational_log=full_log,
            )
            incident_id = await self.storage_port.save_incident(session_id, incident)

            pleading = await self.triage_service.generate_pleading(incident)
            await self.storage_port.save_legal_application(incident_id, pleading)
            await self.storage_port.update_session_stage(session_id, "drafted")
            await self.storage_port.save_message(session_id, "assistant", clean_reply)

            return ChatResponse(
                session_id=session_id,
                reply=clean_reply,
                stage="drafted",
                incident=incident,
                pleading=pleading
            )

        await self.storage_port.save_message(session_id, "assistant", reply)
        return ChatResponse(
            session_id=session_id,
            reply=reply,
            stage="gathering"
        )

    async def execute_stream(
        self,
        user_id: UUID,
        message: str,
        session_id: Optional[UUID] = None
    ) -> AsyncGenerator[dict, None]:
        try:
            if session_id is None:
                session_id = await self.storage_port.create_session(user_id)

            await self.storage_port.save_message(session_id, "user", message)
            history = await self.storage_port.get_session_history(session_id, limit=10)

            # RAG Injection — inject statute references (not full text) to guide the chat response
            try:
                query_embedding = await self.vector_db_port.generate_embedding(message)
                statutes = await self.vector_db_port.query_statutes(query_embedding, limit=3)
                context_str = "\n\nRelevant statutory references for this query:\n" + "\n".join(
                    f"- {s.act_title}, {s.section_number}" for s in statutes
                )
                rag_prompt = LEGAL_CHAT_SYSTEM_PROMPT + context_str
            except Exception:
                rag_prompt = LEGAL_CHAT_SYSTEM_PROMPT

            full_reply = ""
            async for chunk in self.llm_port.generate_chat_stream(
                system_instruction=rag_prompt,
                history=history,
            ):
                full_reply += chunk
                yield {"type": "token", "content": chunk}

            if TRIAGE_SENTINEL in full_reply:
                clean_reply = full_reply.replace(TRIAGE_SENTINEL, "").strip()
                full_log = "\n".join(
                    f"{'User' if msg.role == 'user' else 'Assistant'}: {msg.content}"
                    for msg in history
                )
                incident = await self.triage_service.execute(
                    conversational_log=full_log,
                )
                incident_id = await self.storage_port.save_incident(session_id, incident)
                pleading = await self.triage_service.generate_pleading(incident)
                await self.storage_port.save_legal_application(incident_id, pleading)
                await self.storage_port.update_session_stage(session_id, "drafted")
                await self.storage_port.save_message(session_id, "assistant", clean_reply)
                yield {
                    "type": "done",
                    "session_id": str(session_id),
                    "stage": "drafted",
                    "incident": incident.model_dump(mode="json"),
                    "pleading": pleading.model_dump(mode="json"),
                }
            else:
                await self.storage_port.save_message(session_id, "assistant", full_reply)
                yield {"type": "done", "session_id": str(session_id), "stage": "gathering"}

        except Exception as e:
            yield {"type": "error", "detail": str(e)}
