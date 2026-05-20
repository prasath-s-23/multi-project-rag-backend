from __future__ import annotations

from typing import Any
from qdrant_client import QdrantClient
from qdrant_client.http import models as qm

from config import settings


class VectorStore:
    """Single-collection Qdrant store with metadata-only project isolation."""

    def __init__(self, dimension: int) -> None:
        self.client = QdrantClient(url=settings.QDRANT_URL)
        self.collection = settings.QDRANT_COLLECTION
        self.dimension = dimension
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        existing = {c.name for c in self.client.get_collections().collections}
        if self.collection not in existing:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=qm.VectorParams(size=self.dimension, distance=qm.Distance.COSINE),
            )
            # Payload indexes for fast metadata filtering.
            self.client.create_payload_index(
                self.collection, "project_id", field_schema=qm.PayloadSchemaType.KEYWORD
            )
            self.client.create_payload_index(
                self.collection, "document_name", field_schema=qm.PayloadSchemaType.KEYWORD
            )

    def upsert(self, points: list[dict[str, Any]]) -> None:
        if not points:
            return
        self.client.upsert(
            collection_name=self.collection,
            points=[
                qm.PointStruct(id=p["id"], vector=p["vector"], payload=p["payload"])
                for p in points
            ],
        )

    def search(
        self,
        vector: list[float],
        allowed_projects: list[str],
        top_k: int,
    ) -> list[dict[str, Any]]:
        if not allowed_projects:
            return []
        flt = qm.Filter(
            must=[
                qm.FieldCondition(
                    key="project_id",
                    match=qm.MatchAny(any=list(allowed_projects)),
                )
            ]
        )
        results = self.client.search(
            collection_name=self.collection,
            query_vector=vector,
            query_filter=flt,
            limit=top_k,
            with_payload=True,
        )
        return [
            {"id": r.id, "score": r.score, "payload": r.payload or {}}
            for r in results
        ]

    def delete_by_project(self, project_id: str) -> None:
        self.client.delete(
            collection_name=self.collection,
            points_selector=qm.FilterSelector(
                filter=qm.Filter(
                    must=[qm.FieldCondition(key="project_id", match=qm.MatchValue(value=project_id))]
                )
            ),
        )

    def count_for_project(self, project_id: str) -> int:
        result = self.client.count(
            collection_name=self.collection,
            count_filter=qm.Filter(
                must=[qm.FieldCondition(key="project_id", match=qm.MatchValue(value=project_id))]
            ),
            exact=True,
        )
        return result.count


_store: VectorStore | None = None


def get_vector_store(dimension: int) -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore(dimension=dimension)
    return _store
