from __future__ import annotations

import uuid
from pathlib import Path

from config import settings
from embeddings.embedder import get_embedder
from parsers.document_parser import chunk_text, parse_document
from project_manager.project_manager import get_project_manager
from storage import paths as P
from vector_store.qdrant_client import get_vector_store


class IngestionService:
    def __init__(self) -> None:
        self.embedder = get_embedder()
        self.projects = get_project_manager()

    def ingest_file(self, project_id: str, file_path: Path, document_name: str) -> dict:
        if not self.projects.exists(project_id):
            raise ValueError(f"Project '{project_id}' not found.")

        text = parse_document(file_path)
        chunks = chunk_text(text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        if not chunks:
            return {"chunks_ingested": 0, "document_name": document_name}

        vectors = self.embedder.embed(chunks)
        store = get_vector_store(self.embedder.dimension)
        related = self.projects.get_relations(project_id)

        points = []
        for i, (chunk, vec) in enumerate(zip(chunks, vectors)):
            points.append({
                "id": str(uuid.uuid4()),
                "vector": vec,
                "payload": {
                    "project_id": project_id,
                    "document_name": document_name,
                    "chunk_id": f"{document_name}#{i}",
                    "text": chunk,
                    "tags": [],
                    "related_projects": list(related),
                },
            })

        store.upsert(points)

        processed = P.project_processed_dir(project_id) / f"{document_name}.txt"
        processed.write_text(text, encoding="utf-8")

        return {"chunks_ingested": len(points), "document_name": document_name}


_ingestion: IngestionService | None = None


def get_ingestion_service() -> IngestionService:
    global _ingestion
    if _ingestion is None:
        _ingestion = IngestionService()
    return _ingestion
