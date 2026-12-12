"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    demo_cache: bool = False
    database_path: str = "./data/haqbridge.db"
    upload_dir: str = "./data/uploads"
    cache_dir: str = "./data/cache"
    max_upload_mb: int = 10
    max_documents_per_case: int = 5
    frontend_origin: str = "http://localhost:5173"
    gemini_timeout_seconds: float = 60.0

    @property
    def resolved_database_path(self) -> Path:
        p = Path(self.database_path)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

    @property
    def resolved_upload_dir(self) -> Path:
        p = Path(self.upload_dir)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

    @property
    def resolved_cache_dir(self) -> Path:
        p = Path(self.cache_dir)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

    @property
    def demo_data_dir(self) -> Path:
        return (PROJECT_ROOT / "demo_data").resolve()

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


def ensure_storage_dirs(settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    cfg.resolved_database_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.resolved_upload_dir.mkdir(parents=True, exist_ok=True)
    cfg.resolved_cache_dir.mkdir(parents=True, exist_ok=True)
