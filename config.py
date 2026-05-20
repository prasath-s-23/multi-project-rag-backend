import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class Settings:
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    QDRANT_COLLECTION: str = os.getenv("QDRANT_COLLECTION", "main_collection")

    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "bge-small")
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", "bge")

    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "change_me_admin")

    _here = Path(__file__).resolve().parent
    STORAGE_DIR: Path = Path(os.getenv("STORAGE_DIR", str(_here / "data"))).resolve()

    SESSION_TTL_MINUTES: int = int(os.getenv("SESSION_TTL_MINUTES", "30"))
    ADMIN_LOCK_STALE_MINUTES: int = int(os.getenv("ADMIN_LOCK_STALE_MINUTES", "30"))

    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "800"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "120"))
    TOP_K: int = int(os.getenv("TOP_K", "5"))

    ALLOWED_ORIGINS: list[str] = [
        o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o.strip()
    ]


settings = Settings()
settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
(settings.STORAGE_DIR / "projects").mkdir(parents=True, exist_ok=True)
(settings.STORAGE_DIR / "temp").mkdir(parents=True, exist_ok=True)
