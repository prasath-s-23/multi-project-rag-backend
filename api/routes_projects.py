from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from api.deps import require_admin
from embeddings.embedder import get_embedder
from models.schemas import ProjectCreateRequest, ProjectInfo, RelationRequest
from parsers.document_parser import SUPPORTED
from project_manager.project_manager import ProjectError, get_project_manager
from services.ingestion_service import get_ingestion_service
from storage import paths as P
from vector_store.qdrant_client import get_vector_store

router = APIRouter(tags=["projects"])


def _info_for(cfg: dict) -> ProjectInfo:
    embedder = get_embedder()
    try:
        store = get_vector_store(embedder.dimension)
        count = store.count_for_project(cfg["project_id"])
    except Exception:
        count = 0
    return ProjectInfo(
        project_id=cfg["project_id"],
        name=cfg["name"],
        created_at=cfg["created_at"],
        embedding_model=cfg.get("embedding_model", ""),
        document_count=count,
    )


@router.get("/projects", response_model=list[ProjectInfo])
async def list_projects():
    pm = get_project_manager()
    return [_info_for(c) for c in pm.list_projects()]


@router.get("/projects/{project_id}")
async def get_project(project_id: str):
    pm = get_project_manager()
    try:
        cfg = pm.get(project_id)
    except ProjectError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {
        "project": _info_for(cfg).model_dump(),
        "related_projects": pm.get_relations(project_id),
    }


@router.post("/project/create", response_model=ProjectInfo)
async def project_create(req: ProjectCreateRequest, _: str = Depends(require_admin)):
    pm = get_project_manager()
    try:
        cfg = pm.create(req.name, req.embedding_model)
    except ProjectError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _info_for(cfg)


@router.delete("/project/delete/{project_id}")
async def project_delete(project_id: str, _: str = Depends(require_admin)):
    pm = get_project_manager()
    try:
        pm.get(project_id)
    except ProjectError as e:
        raise HTTPException(status_code=404, detail=str(e))
    try:
        embedder = get_embedder()
        store = get_vector_store(embedder.dimension)
        store.delete_by_project(project_id)
    except Exception:
        pass
    pm.delete(project_id)
    return {"ok": True}


@router.post("/project/upload")
async def project_upload(
    project_id: str = Form(...),
    file: UploadFile = File(...),
    _: str = Depends(require_admin),
):
    pm = get_project_manager()
    if not pm.exists(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")

    name = file.filename or "upload"
    suffix = Path(name).suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix}'. Allowed: {sorted(SUPPORTED)}",
        )

    uploads_dir = P.project_uploads_dir(project_id)
    target = uploads_dir / name
    with target.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    ingestion = get_ingestion_service()
    try:
        result = ingestion.ingest_file(project_id, target, name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")
    return result


@router.post("/project/relation/add")
async def project_relation_add(req: RelationRequest, _: str = Depends(require_admin)):
    pm = get_project_manager()
    try:
        related = pm.add_relation(req.project_id, req.related_project_id)
    except ProjectError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"related_projects": related}


@router.post("/project/relation/remove")
async def project_relation_remove(req: RelationRequest, _: str = Depends(require_admin)):
    pm = get_project_manager()
    related = pm.remove_relation(req.project_id, req.related_project_id)
    return {"related_projects": related}
