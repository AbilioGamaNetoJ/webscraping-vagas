"""Application configuration loaded from root .env."""
from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
PDFS_DIR = DATA_DIR / "pdfs"
SEED_DIR = REPO_ROOT / "backend" / "seed"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = "postgresql+psycopg://vagas:vagas_local_dev@127.0.0.1:5432/vagas_hub"

    # Local services
    backend_port: int = 8010
    frontend_port: int = 5173
    latex_compiler_url: str = "http://127.0.0.1:8085"

    # AI defaults
    default_ai_provider: str = "claude_cli"
    default_claude_model: str = "opus"
    default_claude_effort: str = "high"
    default_codex_model: str = "gpt-6.1-terra"
    default_codex_effort: str = "xhigh"

    # Optional API key fallbacks
    zai_api_key: str = ""
    zai_model: str = "glm-5.3-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"

    # Subprocess timeouts (seconds)
    ai_timeout_seconds: int = 240
    latex_timeout_seconds: int = 45


settings = Settings()
