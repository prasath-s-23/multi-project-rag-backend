from __future__ import annotations

from fastapi import Header, HTTPException, status

from admin.lock_manager import AdminLockError, get_admin_lock


def require_admin(x_admin_session: str | None = Header(default=None)) -> str:
    try:
        get_admin_lock().require(x_admin_session)
    except AdminLockError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    return x_admin_session or ""
