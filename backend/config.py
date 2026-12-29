"""Application configuration and strict read-only policy settings for SEYONEX AI."""

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "SEYONEX AI"
    APP_SUBTITLE: str = "Autonomous Incident Intelligence & Remediation Advisory System"
    APP_TAGLINE: str = "From Signal to Root Cause. From Diagnosis to Approved Action."
    APP_VERSION: str = "2.0.0"
    TEAM_NAME: str = "SEYONIC"
    TEAM_MEMBERS: List[str] = ["KIRUTHIKA S", "SHANMUGAPRIYAN M A"]
    DEVELOPMENT_ENV: str = "Google Antigravity"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # Non-negotiable read-only advisory guarantees
    SEYONEX_READ_ONLY_MODE: bool = True
    SEYONEX_ALLOW_REMEDIATION_EXECUTION: bool = False
    SEYONEX_RBAC_ENABLED: bool = True

    # Database (defaults to PostgreSQL when available, or configured via DATABASE_URL)
    DATABASE_URL: str = "sqlite:///./seyonex.db"

    # Model / Prompt provenance
    LLM_PROVIDER: str = "deterministic"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GOOGLE_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    PROMPT_VERSION: str = "seyonex-prompts-v2.0.0"
    MODEL_IDENTIFIER: str = "seyonex-analytical-orchestrator"
    MODEL_VERSION: str = "2.0.0-evidence-grounded"

    # Read-only external integrations (empty => simulated connectors clearly labeled)
    PROMETHEUS_READONLY_URL: str = ""
    OPENSEARCH_READONLY_URL: str = ""
    OTEL_COLLECTOR_READONLY_URL: str = ""
    GCP_PROJECT_ID: str = ""

    # Investigation & Retrieval configuration
    MAX_AGENT_RETRIES: int = 2
    AGENT_TIMEOUT_SECONDS: float = 15.0
    DATA_RETENTION_DAYS: int = 90
    VECTOR_BACKEND: str = "hybrid_faiss_pgvector"
    MAX_UPLOAD_BYTES: int = 1_048_576  # 1 MB safe JSON upload cap

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def database_backend(self) -> str:
        url = self.DATABASE_URL.lower()
        if "postgresql" in url:
            return "postgresql"
        if "sqlite" in url:
            return "sqlite"
        return "other"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    # Enforce read-only invariants even if overridden via env
    settings.SEYONEX_READ_ONLY_MODE = True
    settings.SEYONEX_ALLOW_REMEDIATION_EXECUTION = False
    return settings
