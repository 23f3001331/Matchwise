import logging
from dataclasses import dataclass
from typing import Any

from app.config import Settings
from app.services.classifier import CategoryClassifier
from app.services.embedding import Embedder, SentenceTransformerEmbedder
from app.services.rag import LCEmbeddings, build_llm
from app.services.skills import SkillExtractor
from app.services.store import ChromaJobStore, ensure_ingested

log = logging.getLogger("matchwise")


@dataclass
class Services:
    embedder: Embedder
    tfidf: Any  # fitted sklearn TfidfVectorizer
    skills: SkillExtractor
    store: ChromaJobStore
    llm: Any = None  # LangChain chat model (Runnable) or None when HF_TOKEN is not set
    classifier: CategoryClassifier | None = None
    vectorstore: Any = None  # LangChain Chroma over the same collection


def build_services(s: Settings) -> Services:
    """Load everything once at startup (models are slow to load, cheap to reuse)."""
    import joblib

    embedder = SentenceTransformerEmbedder(s.embedding_model)
    store = ChromaJobStore.from_settings(s)
    if s.auto_ingest:
        ensure_ingested(store, s.ml_dir, embedder)
    llm = build_llm(s)
    if llm is None:
        log.warning("HF_TOKEN not set: /ask will return 503")
    return Services(
        embedder=embedder,
        tfidf=joblib.load(s.ml_dir / "tfidf_vectorizer_classifier.pkl"),
        skills=SkillExtractor.from_file(s.ml_dir / "skills_vocab.json"),
        store=store,
        llm=llm,
        vectorstore=store.as_vectorstore(LCEmbeddings(embedder)),
        classifier=CategoryClassifier.load(s.ml_dir),
    )
