import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.config import Settings
from app.services.classifier import CategoryClassifier
from app.services.embedding import Embedder, GeminiEmbedder
from app.services.rag import build_llm, make_chat_model
from app.services.skills import SkillExtractor
from app.services.store import JobStore

log = logging.getLogger("matchwise")


@dataclass
class Services:
    embedder: Embedder
    tfidf: Any  # fitted sklearn TfidfVectorizer
    skills: SkillExtractor
    store: JobStore
    llm: Any = None  # LangChain chat model (Runnable) or None when no LLM key is set
    classifier: CategoryClassifier | None = None
    vectorstore: Any = None  # what the RAG chain searches
    llm_factory: Callable[..., Any] = make_chat_model  # builds a model for a user's own key


def build_services(s: Settings) -> Services:
    """Load everything once at startup (models are slow to load, cheap to reuse)."""
    import joblib

    embedder = GeminiEmbedder(s.gemini_api_key, s.embedding_model, s.embedding_dimensions)
    store = JobStore.load(s.ml_dir, embedder)
    llm = build_llm(s)
    if llm is None:
        log.warning(
            "No LLM key set (GEMINI_API_KEY, OPENROUTER_API_KEY or LLM_API_KEY): /ask will return 503"
        )
    return Services(
        embedder=embedder,
        tfidf=joblib.load(s.ml_dir / "tfidf_vectorizer_classifier.pkl"),
        skills=SkillExtractor.from_file(s.ml_dir / "skills_vocab.json"),
        store=store,
        llm=llm,
        vectorstore=store,
        classifier=CategoryClassifier.load(s.ml_dir),
    )
