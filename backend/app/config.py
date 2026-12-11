from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, loaded from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    database_url: str = "postgresql+asyncpg://mli:mli@localhost:55432/mli"

    extract_model: str = "claude-sonnet-4-6"
    triage_model: str = "claude-haiku-4-5"
    rag_model: str = "claude-sonnet-4-6"

    embed_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embed_dim: int = 384
    # Force the deterministic hashing embedder (skips the fastembed model
    # download) — handy for CI and fully-offline runs.
    embed_fallback: bool = False

    pseudonymize_before_llm: bool = False
    frontend_origin: str = "http://localhost:5173"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.anthropic_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
