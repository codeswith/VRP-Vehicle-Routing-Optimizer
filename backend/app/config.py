from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    database_url: str = "postgresql+psycopg://vrp:vrp@localhost:5433/vrp"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "vrp-neo4j-pass"

    jwt_secret: str = "dev-only-change-me-please-use-32+chars"
    jwt_minutes: int = 60 * 12
    admin_email: str = "admin@vrp.local"
    admin_password: str = "ChangeMe123!"
    allow_signup: bool = True
    cors_origins: str = "http://localhost:3000"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-opus-5-5"

    # AI Studio generator: "auto" = Claude if credentials exist, else a local/free OpenAI-compatible server
    # (Ollama by default), else retrieval-only. Force with "anthropic" | "openai" | "none".
    llm_provider: str = "auto"
    llm_base_url: str = "http://localhost:11434/v1"   # Ollama; also Groq, OpenRouter, Gemini (OpenAI-compatible)
    llm_api_key: str = ""
    llm_model: str = ""                               # empty = first chat model Ollama reports

    max_locations: int = 500
    solver_workers: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()
