"""Job postings and their vectors, held in memory. Built by scripts/build_model.py."""

import json
import logging
from pathlib import Path

import numpy as np
from langchain_core.documents import Document

log = logging.getLogger("matchwise.store")


class JobStore:
    def __init__(self, jobs: list[dict], vectors: np.ndarray, embedder):
        if len(jobs) != len(vectors):
            raise ValueError(f"{len(vectors)} vectors but {len(jobs)} jobs; rebuild with build_model")
        self._jobs, self._vectors, self._embedder = jobs, vectors, embedder

    @classmethod
    def load(cls, folder: Path, embedder) -> "JobStore":
        jobs_file, vectors_file = folder / "jobs.json", folder / "jobs.npy"
        if not (jobs_file.exists() and vectors_file.exists()):
            log.warning("No job postings in %s; /ask has no retrieval context", folder)
            return cls([], np.empty((0, 0)), embedder)
        jobs = json.loads(jobs_file.read_text(encoding="utf-8"))
        return cls(jobs, np.load(vectors_file), embedder)

    def count(self) -> int:
        return len(self._jobs)

    def similarity_search_with_score(self, query: str, k: int = 5) -> list[tuple[Document, float]]:
        """Returns (document, cosine distance), closest first."""
        if not self._jobs:
            return []
        # both sides are unit length, so the dot product is the cosine similarity
        similarity = self._vectors @ self._embedder.encode([query])[0]
        return [
            (
                Document(
                    id=str(i),
                    page_content=self._jobs[i]["text"],
                    metadata={"title": self._jobs[i]["title"], "category": self._jobs[i]["category"]},
                ),
                float(1.0 - similarity[i]),
            )
            for i in np.argsort(-similarity)[:k]
        ]
