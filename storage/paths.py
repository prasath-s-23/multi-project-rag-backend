from pathlib import Path
from config import settings


def storage_root() -> Path:
    return settings.STORAGE_DIR


def projects_root() -> Path:
    return settings.STORAGE_DIR / "projects"


def temp_root() -> Path:
    return settings.STORAGE_DIR / "temp"


def admin_lock_path() -> Path:
    return settings.STORAGE_DIR / "admin.lock"


def project_dir(project_id: str) -> Path:
    return projects_root() / project_id


def project_config_path(project_id: str) -> Path:
    return project_dir(project_id) / "project.json"


def project_relations_path(project_id: str) -> Path:
    return project_dir(project_id) / "relations.json"


def project_uploads_dir(project_id: str) -> Path:
    return project_dir(project_id) / "uploads"


def project_processed_dir(project_id: str) -> Path:
    return project_dir(project_id) / "processed"


def project_cache_dir(project_id: str) -> Path:
    return project_dir(project_id) / "cache"


def ensure_project_dirs(project_id: str) -> None:
    project_dir(project_id).mkdir(parents=True, exist_ok=True)
    project_uploads_dir(project_id).mkdir(parents=True, exist_ok=True)
    project_processed_dir(project_id).mkdir(parents=True, exist_ok=True)
    project_cache_dir(project_id).mkdir(parents=True, exist_ok=True)
