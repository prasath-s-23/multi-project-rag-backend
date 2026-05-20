from __future__ import annotations

import json
import re
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import settings
from storage import paths as P


_slug_re = re.compile(r"[^a-z0-9_-]+")


def slugify(name: str) -> str:
    s = name.strip().lower().replace(" ", "_")
    s = _slug_re.sub("", s)
    return s or "project"


class ProjectError(Exception):
    pass


class ProjectManager:
    def __init__(self) -> None:
        self._mu = threading.Lock()

    def _read_json(self, path: Path) -> dict[str, Any]:
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def list_projects(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        root = P.projects_root()
        if not root.exists():
            return out
        for d in sorted(p for p in root.iterdir() if p.is_dir()):
            cfg_path = P.project_config_path(d.name)
            if cfg_path.exists():
                try:
                    cfg = self._read_json(cfg_path)
                    out.append(cfg)
                except Exception:
                    continue
        return out

    def exists(self, project_id: str) -> bool:
        return P.project_config_path(project_id).exists()

    def get(self, project_id: str) -> dict[str, Any]:
        if not self.exists(project_id):
            raise ProjectError(f"Project '{project_id}' not found.")
        return self._read_json(P.project_config_path(project_id))

    def create(self, name: str, embedding_model: str | None = None) -> dict[str, Any]:
        with self._mu:
            pid = slugify(name)
            if self.exists(pid):
                raise ProjectError(f"Project '{pid}' already exists.")
            P.ensure_project_dirs(pid)
            cfg = {
                "project_id": pid,
                "name": name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "embedding_model": embedding_model or settings.EMBEDDING_MODEL,
            }
            self._write_json(P.project_config_path(pid), cfg)
            self._write_json(P.project_relations_path(pid), {"related_projects": []})
            return cfg

    def delete(self, project_id: str) -> None:
        with self._mu:
            if not self.exists(project_id):
                raise ProjectError(f"Project '{project_id}' not found.")
            shutil.rmtree(P.project_dir(project_id), ignore_errors=True)
            # Sweep relations from siblings.
            for other in self.list_projects():
                oid = other["project_id"]
                rel_path = P.project_relations_path(oid)
                if not rel_path.exists():
                    continue
                rel = self._read_json(rel_path)
                related = [r for r in rel.get("related_projects", []) if r != project_id]
                if related != rel.get("related_projects", []):
                    rel["related_projects"] = related
                    self._write_json(rel_path, rel)

    def get_relations(self, project_id: str) -> list[str]:
        if not self.exists(project_id):
            raise ProjectError(f"Project '{project_id}' not found.")
        rel_path = P.project_relations_path(project_id)
        if not rel_path.exists():
            return []
        return self._read_json(rel_path).get("related_projects", []) or []

    def add_relation(self, project_id: str, related_project_id: str) -> list[str]:
        with self._mu:
            if project_id == related_project_id:
                raise ProjectError("A project cannot relate to itself.")
            if not self.exists(project_id) or not self.exists(related_project_id):
                raise ProjectError("One of the projects does not exist.")
            rel_path = P.project_relations_path(project_id)
            data = self._read_json(rel_path) if rel_path.exists() else {"related_projects": []}
            rels = set(data.get("related_projects", []))
            rels.add(related_project_id)
            data["related_projects"] = sorted(rels)
            self._write_json(rel_path, data)
            return data["related_projects"]

    def remove_relation(self, project_id: str, related_project_id: str) -> list[str]:
        with self._mu:
            rel_path = P.project_relations_path(project_id)
            if not rel_path.exists():
                return []
            data = self._read_json(rel_path)
            rels = [r for r in data.get("related_projects", []) if r != related_project_id]
            data["related_projects"] = rels
            self._write_json(rel_path, data)
            return rels


_project_manager: ProjectManager | None = None


def get_project_manager() -> ProjectManager:
    global _project_manager
    if _project_manager is None:
        _project_manager = ProjectManager()
    return _project_manager
