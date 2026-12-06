"""Runtime configuration. Secrets are not given defaults."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _discover_root() -> Path:
    """Repo root locally; package parent in the Docker image (/app)."""
    here = Path(__file__).resolve().parent
    for path in (here, *here.parents):
        if (path / "docker-compose.yml").is_file() or (path / ".env").is_file():
            return path
        if path.parent == path:
            break
    # Docker image layout: /app/app/config.py → /app
    return here.parent


ROOT_DIR = _discover_root()
_ENV_FILE = ROOT_DIR / ".env"


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE if _ENV_FILE.is_file() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    api_token: str | None = None
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    require_api_token: bool = False
    # None → auto: off when REQUIRE_API_TOKEN, on for local/dev.
    expose_docs: bool | None = None
    # Ollama Cloud (OpenAI-compatible); required for on-demand triage summaries.
    ollama_api_key: str | None = None
    ollama_base_url: str = "https://ollama.com/v1"
    ollama_model: str = "gemma4:31b"

    @field_validator("ollama_api_key", mode="before")
    @classmethod
    def empty_ollama_key_as_none(cls, value):
        if value is None:
            return None
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @field_validator("ollama_base_url", mode="before")
    @classmethod
    def empty_ollama_base_url_as_default(cls, value):
        # Compose often injects OLLAMA_BASE_URL= when unset; that must not
        # wipe the OpenAI-compatible Cloud default.
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return "https://ollama.com/v1"
        return value

    @field_validator("ollama_model", mode="before")
    @classmethod
    def empty_ollama_model_as_default(cls, value):
        if value is None or (isinstance(value, str) and value.strip() == ""):
            return "gemma4:31b"
        return value

    @field_validator("api_token", mode="before")
    @classmethod
    def empty_token_as_none(cls, value):
        if value is None:
            return None
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @field_validator("require_api_token", mode="before")
    @classmethod
    def truthy_require_token(cls, value):
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    @field_validator("expose_docs", mode="before")
    @classmethod
    def truthy_expose_docs(cls, value):
        if value is None:
            return None
        if isinstance(value, str) and value.strip() == "":
            return None
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    def docs_enabled(self) -> bool:
        if self.expose_docs is not None:
            return self.expose_docs
        return not self.require_api_token

    def cors_origins(self) -> list[str]:
        return [part.strip() for part in self.allowed_origins.split(",") if part.strip()]


@lru_cache
def get_config() -> AppConfig:
    return AppConfig()
