from __future__ import annotations

import io
import json

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from models.schemas import (
    ChatRequest,
    ChatResponse,
    ProjectSwitchRequest,
    SessionCreateResponse,
)
from project_manager.project_manager import get_project_manager
from services.chat_service import get_chat_service
from sessions.session_manager import SessionError, get_session_manager

router = APIRouter(tags=["session"])


@router.post("/session/create", response_model=SessionCreateResponse)
async def session_create():
    data = get_session_manager().create()
    return SessionCreateResponse(**data)


@router.post("/session/end")
async def session_end(req: dict):
    sid = req.get("session_id")
    if sid:
        get_session_manager().end(sid)
    return {"ok": True}


@router.post("/project/switch")
async def project_switch(req: ProjectSwitchRequest):
    pm = get_project_manager()
    if not pm.exists(req.project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        sess = get_session_manager().set_active_project(req.session_id, req.project_id)
    except SessionError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {
        "active_project": sess["active_project"],
        "memory_size": len(sess["project_memories"].get(req.project_id, [])),
    }


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        result = get_chat_service().chat(req.session_id, req.message)
    except SessionError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat failed: {e}")
    return ChatResponse(**result)


@router.get("/session/export")
async def session_export(session_id: str):
    try:
        payload = get_session_manager().export(session_id)
    except SessionError as e:
        raise HTTPException(status_code=404, detail=str(e))
    buf = io.BytesIO(json.dumps(payload, indent=2).encode("utf-8"))
    return StreamingResponse(
        buf,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="session.json"'},
    )


@router.post("/session/import")
async def session_import(session_id: str, file: UploadFile = File(...)):
    try:
        raw = (await file.read()).decode("utf-8", errors="ignore")
        payload = json.loads(raw)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}")
    pm = get_project_manager()
    valid = {p["project_id"] for p in pm.list_projects()}
    try:
        result = get_session_manager().import_into(session_id, payload, valid)
    except SessionError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return result
