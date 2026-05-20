from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

from config import settings
from storage.paths import admin_lock_path


class AdminLockError(Exception):
    pass


class AdminLockManager:
    """File-based single-admin lock. Heartbeat-driven stale eviction."""

    def __init__(self) -> None:
        self._mu = threading.Lock()

    def _read(self) -> dict | None:
        p = admin_lock_path()
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None

    def _write(self, data: dict) -> None:
        admin_lock_path().write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _delete(self) -> None:
        p = admin_lock_path()
        if p.exists():
            p.unlink()

    def _is_stale(self, lock: dict) -> bool:
        ts = lock.get("last_heartbeat") or lock.get("created_at")
        if not ts:
            return True
        try:
            t = datetime.fromisoformat(ts)
        except Exception:
            return True
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        age = datetime.now(timezone.utc) - t
        return age > timedelta(minutes=settings.ADMIN_LOCK_STALE_MINUTES)

    def acquire(self, password: str) -> dict:
        if password != settings.ADMIN_PASSWORD:
            raise AdminLockError("Invalid admin password.")
        with self._mu:
            existing = self._read()
            if existing and not self._is_stale(existing):
                raise AdminLockError("Another admin session is already active.")
            now = datetime.now(timezone.utc).isoformat()
            data = {
                "session_id": str(uuid.uuid4()),
                "created_at": now,
                "last_heartbeat": now,
            }
            self._write(data)
            return data

    def heartbeat(self, session_id: str) -> None:
        with self._mu:
            existing = self._read()
            if not existing or existing.get("session_id") != session_id:
                raise AdminLockError("No active admin session for this id.")
            existing["last_heartbeat"] = datetime.now(timezone.utc).isoformat()
            self._write(existing)

    def release(self, session_id: str) -> None:
        with self._mu:
            existing = self._read()
            if not existing or existing.get("session_id") != session_id:
                return
            self._delete()

    def require(self, session_id: str | None) -> None:
        with self._mu:
            existing = self._read()
            if not existing:
                raise AdminLockError("No active admin session.")
            if self._is_stale(existing):
                self._delete()
                raise AdminLockError("Admin session expired.")
            if not session_id or existing.get("session_id") != session_id:
                raise AdminLockError("Invalid admin session.")

    def status(self) -> dict | None:
        with self._mu:
            existing = self._read()
            if not existing:
                return None
            if self._is_stale(existing):
                self._delete()
                return None
            return existing


_lock_manager: AdminLockManager | None = None


def get_admin_lock() -> AdminLockManager:
    global _lock_manager
    if _lock_manager is None:
        _lock_manager = AdminLockManager()
    return _lock_manager
