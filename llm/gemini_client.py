from __future__ import annotations

from typing import Any
from config import settings


SYSTEM_PROMPT = (
    "You are a helpful project-specific assistant. Use the provided context "
    "chunks when relevant. Cite source documents in-line as [document_name]. "
    "If the context does not contain the answer, say you do not know."
)


class GeminiClient:
    def __init__(self) -> None:
        self._model = None

    def _ensure(self):
        if self._model is None:
            if not settings.GEMINI_API_KEY:
                raise RuntimeError("GEMINI_API_KEY missing.")
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(
                settings.GEMINI_MODEL, system_instruction=SYSTEM_PROMPT
            )
        return self._model

    def generate(
        self,
        user_message: str,
        memory: list[dict[str, Any]],
        retrieved_chunks: list[dict[str, Any]],
    ) -> str:
        model = self._ensure()

        history: list[dict[str, Any]] = []
        for m in memory:
            role = "user" if m.get("role") == "user" else "model"
            history.append({"role": role, "parts": [m.get("content", "")]})

        context_block = ""
        if retrieved_chunks:
            lines = []
            for i, c in enumerate(retrieved_chunks, 1):
                payload = c.get("payload", {})
                doc = payload.get("document_name", "unknown")
                proj = payload.get("project_id", "unknown")
                text = payload.get("text", "")
                lines.append(f"[{i}] (project={proj}, document={doc})\n{text}")
            context_block = "Context:\n" + "\n\n".join(lines) + "\n\n"

        prompt = f"{context_block}User question:\n{user_message}"

        chat = model.start_chat(history=history)
        resp = chat.send_message(prompt)
        return getattr(resp, "text", "") or ""


_gemini: GeminiClient | None = None


def get_gemini() -> GeminiClient:
    global _gemini
    if _gemini is None:
        _gemini = GeminiClient()
    return _gemini
