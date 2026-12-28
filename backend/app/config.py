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

    # --- database (users, resumes, history) ---
    database_url: str = "sqlite:///./matchwise.db"

    # --- ML / RAG ---
    hf_token: str | None = None
    llm_model: str = "meta-llama/Llama-3.1-8B-Instruct"
    llm_base_url: str = "https://router.huggingface.co/v1"  # HF Inference Providers (OpenAI-compatible)
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    ml_dir: Path = Path("../ml")  # folder from the notebooks: skills_vocab.json, *.pkl, data/
    chroma_host: str | None = None  # set => talk to the Chroma server (docker); unset => local files
    chroma_port: int = 8000
    chroma_path: Path = Path("./chroma_data")
    chroma_collection: str = "jobs"
    auto_ingest: bool = True

    @property
    def key_set(self) -> list[str]:
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
