from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any

from config import settings


class SessionError(Exception):
    pass


class SessionManager:
    """RAM-only chat sessions. Per-project memory isolation."""

    def __init__(self) -> None:
        self._mu = threading.Lock()
        self._sessions: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _expired(self, sess: dict[str, Any]) -> bool:
        last = sess.get("last_activity") or sess.get("created_at")
        try:
            t = datetime.fromisoformat(last)
        except Exception:
            return True
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - t) > timedelta(minutes=settings.SESSION_TTL_MINUTES)

    def _purge_locked(self) -> None:
        dead = [sid for sid, s in self._sessions.items() if self._expired(s)]
        for sid in dead:
            self._sessions.pop(sid, None)

    def create(self) -> dict[str, Any]:
        with self._mu:
            self._purge_locked()
            sid = str(uuid.uuid4())
            now = self._now()
            self._sessions[sid] = {
                "session_id": sid,
                "active_project": None,
                "project_memories": {},
                "created_at": now,
                "last_activity": now,
            }
            return {"session_id": sid, "created_at": now}

    def get(self, session_id: str) -> dict[str, Any]:
        with self._mu:
            sess = self._sessions.get(session_id)
            if not sess or self._expired(sess):
                self._sessions.pop(session_id, None)
                raise SessionError("Session not found or expired.")
            sess["last_activity"] = self._now()
            return sess

    def set_active_project(self, session_id: str, project_id: str) -> dict[str, Any]:
        sess = self.get(session_id)
        with self._mu:
            sess["active_project"] = project_id
            sess["project_memories"].setdefault(project_id, [])
            sess["last_activity"] = self._now()
            return sess

    def append_messages(
        self,
        session_id: str,
        project_id: str,
        user_msg: str,
        assistant_msg: str,
    ) -> None:
        sess = self.get(session_id)
        with self._mu:
            mem = sess["project_memories"].setdefault(project_id, [])
            mem.append({"role": "user", "content": user_msg})
            mem.append({"role": "assistant", "content": assistant_msg})
            sess["last_activity"] = self._now()

    def get_project_memory(self, session_id: str, project_id: str) -> list[dict[str, Any]]:
        sess = self.get(session_id)
        return list(sess["project_memories"].get(project_id, []))

    def end(self, session_id: str) -> None:
        with self._mu:
            self._sessions.pop(session_id, None)

    def export(self, session_id: str) -> dict[str, Any]:
        sess = self.get(session_id)
        return {
            "version": "1.0",
            "created_at": sess["created_at"],
            "active_project": sess.get("active_project"),
            "project_memories": sess.get("project_memories", {}),
        }

    def import_into(
        self,
        session_id: str,
        payload: dict[str, Any],
        valid_projects: set[str],
    ) -> dict[str, Any]:
        sess = self.get(session_id)
        with self._mu:
            memories = payload.get("project_memories", {}) or {}
            filtered = {
                pid: msgs for pid, msgs in memories.items()
                if pid in valid_projects and isinstance(msgs, list)
            }
            sess["project_memories"] = filtered
            active = payload.get("active_project")
            if active in valid_projects:
                sess["active_project"] = active
            elif sess.get("active_project") not in valid_projects:
                sess["active_project"] = None
            sess["last_activity"] = self._now()
            return {
                "restored_projects": list(filtered.keys()),
                "active_project": sess["active_project"],
                "project_memories": filtered,
            }


_session_manager: SessionManager | None = None


def get_session_manager() -> SessionManager:
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
