from __future__ import annotations

from typing import Any

from llm.gemini_client import get_gemini
from retriever.retriever import get_retriever
from sessions.session_manager import SessionError, get_session_manager


class ChatService:
    def __init__(self) -> None:
        self.sessions = get_session_manager()
        self.retriever = get_retriever()
        self.gemini = get_gemini()

    def chat(self, session_id: str, message: str) -> dict[str, Any]:
        session = self.sessions.get(session_id)
        active = session.get("active_project")
        if not active:
            raise SessionError("No active project selected for this session.")

        chunks = self.retriever.retrieve(message, active)
        memory = self.sessions.get_project_memory(session_id, active)

        answer = self.gemini.generate(
            user_message=message,
            memory=memory,
            retrieved_chunks=chunks,
        )

        self.sessions.append_messages(session_id, active, message, answer)

        citations = [
            {
                "document_name": c["payload"].get("document_name"),
                "project_id": c["payload"].get("project_id"),
                "chunk_id": c["payload"].get("chunk_id"),
                "score": c.get("score"),
            }
            for c in chunks
        ]
        return {"answer": answer, "citations": citations}


_chat: ChatService | None = None


def get_chat_service() -> ChatService:
    global _chat
    if _chat is None:
        _chat = ChatService()
    return _chat
