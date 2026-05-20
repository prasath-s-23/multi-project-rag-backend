from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from admin.lock_manager import AdminLockError, get_admin_lock
from api.deps import require_admin
from models.schemas import AdminLoginRequest, AdminLoginResponse, HeartbeatRequest

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/login", response_model=AdminLoginResponse)
async def admin_login(req: AdminLoginRequest):
    try:
        data = get_admin_lock().acquire(req.password)
    except AdminLockError as e:
        raise HTTPException(status_code=401, detail=str(e))
    return AdminLoginResponse(session_id=data["session_id"], created_at=data["created_at"])


@router.post("/heartbeat")
async def admin_heartbeat(req: HeartbeatRequest):
    try:
        get_admin_lock().heartbeat(req.session_id)
    except AdminLockError as e:
        raise HTTPException(status_code=401, detail=str(e))
    return {"ok": True}


@router.post("/logout")
async def admin_logout(session_id: str = Depends(require_admin)):
    get_admin_lock().release(session_id)
    return {"ok": True}


@router.get("/status")
async def admin_status():
    status = get_admin_lock().status()
    return {"locked": status is not None}
