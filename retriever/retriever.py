from __future__ import annotations

from typing import Any

from config import settings
from embeddings.embedder import get_embedder
from project_manager.project_manager import get_project_manager
from vector_store.qdrant_client import get_vector_store


class Retriever:
    """Project-isolated retriever. Always fresh per query."""

    def __init__(self) -> None:
        self.embedder = get_embedder()
        self.projects = get_project_manager()

    def allowed_projects(self, active_project: str) -> list[str]:
        if not active_project:
            return []
        related = self.projects.get_relations(active_project)
        seen: set[str] = set()
        ordered: list[str] = []
        for pid in [active_project, *related]:
            if pid and pid not in seen and self.projects.exists(pid):
                seen.add(pid)
                ordered.append(pid)
        return ordered

    def retrieve(self, query: str, active_project: str, top_k: int | None = None) -> list[dict[str, Any]]:
        if not active_project:
            return []
        allowed = self.allowed_projects(active_project)
        if not allowed:
            return []
        vector = self.embedder.embed_one(query)
        store = get_vector_store(self.embedder.dimension)
        return store.search(
            vector=vector,
            allowed_projects=allowed,
            top_k=top_k or settings.TOP_K,
        )


_retriever: Retriever | None = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever
