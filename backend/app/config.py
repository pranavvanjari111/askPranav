"""Application settings, read from environment variables / the .env file in the project root."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore", populate_by_name=True)

    # --- MongoDB Atlas (optional: without it the site runs from the data/ folder, analytics in memory)
    mongodb_uri: str = ""
    mongodb_db: str = "pranav_portfolio"
    atlas_vector_index: str = "doc_chunks_vector"

    # --- LLM (any OpenAI-compatible endpoint). Without a key the assistant answers from the documents only.
    openai_api_key: str = Field("", validation_alias=AliasChoices("OPENAI_API_KEY", "LLM_API_KEY"))
    openai_base_url: str = Field("", validation_alias=AliasChoices("OPENAI_BASE_URL", "LLM_BASE_URL"))
    chat_models: str = "gpt-4.1-mini,gpt-4o-mini"  # tried in order
    embedding_model: str = "text-embedding-3-small"

    # --- Admin dashboard (stays locked while empty)
    admin_password: str = ""

    # --- Server
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    geoip_enabled: bool = False  # sends visitor IPs to ip-api.com when true
    visitor_limit: int = 30  # questions per visitor per hour
    site_model_limit: int = 300  # model calls per hour, whole site

    data_dir: Path = ROOT / "data"
    frontend_dist: Path = ROOT / "frontend" / "dist"

    @property
    def model_names(self) -> list[str]:
        return [m.strip() for m in self.chat_models.split(",") if m.strip()]

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
