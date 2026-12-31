from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration comes from environment variables / .env (nothing hard-coded)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- security ---
    api_keys: str = ""  # comma-separated; for service-to-service / external callers
    jwt_secret: str = ""  # signs user login tokens (>= 32 chars)
    jwt_expire_minutes: int = 60 * 8
    cors_origins: str = "http://localhost:5173"
    # Optional. Enables 'use my own AI key': keys are encrypted with this Fernet key.
    # Generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    secrets_key: str | None = None
    allow_custom_llm_url: bool = False  # lets users point at any URL; keep off on a public server (SSRF risk)
    server_llm_fallback: bool = True  # users without their own key may use the server's key, if one is set
    ask_daily_limit_per_user: int = (
        20  # coach questions per user per UTC day on the server's key (0 or less = no limit)
    )
    ask_daily_limit_total: int = (
        500  # across all users per UTC day, protects a free-tier key (0 or less = no limit)
    )

    # Set either or both. Gemini is tried first and OpenRouter is the fallback (same order as RepoChat).
    # When one of these is set, the LLM_* settings above are ignored.
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    openrouter_api_key: str | None = None
    openrouter_model: str = "openai/gpt-4o-mini"

    google_client_id: str | None = None  # enables Sign in with Google

    # --- database (users, resumes, history) ---
    database_url: str = "sqlite:///./matchwise.db"

    # --- ML / RAG ---
    # AI coach: any OpenAI-compatible chat API (Groq, Hugging Face, Ollama, ...)
    llm_api_key: str | None = None
    llm_max_tokens: int = 1000  # reasoning models spend tokens thinking, so leave room for the answer
    llm_reasoning_effort: str | None = None  # "low" | "medium" | "high"; only for reasoning models
    hf_token: str | None = None  # older name; used when LLM_API_KEY is not set
    llm_model: str = "meta-llama/Llama-3.1-8B-Instruct"
    llm_base_url: str = "https://router.huggingface.co/v1"  # HF Inference Providers (OpenAI-compatible)
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768
    ml_dir: Path = Path("model")  # created by: python -m scripts.build_model

    @property
    def key_set(self) -> list[str]:
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
