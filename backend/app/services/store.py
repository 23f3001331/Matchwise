"""Chroma vector store holding the job-posting embeddings built in notebook 05."""

import logging
from dataclasses import dataclass
from pathlib import Path

import numpy as np

log = logging.getLogger("matchwise.store")


@dataclass
class RetrievedJob:
    id: str
    title: str
    category: str
    text: str
    similarity: float


class ChromaJobStore:
    def __init__(self, client, collection: str = "jobs"):
        self._client, self._name = client, collection
        self._col = client.get_or_create_collection(collection, metadata={"hnsw:space": "cosine"})

    def as_vectorstore(self, embeddings):
        """The same collection as a LangChain vector store (used by the RAG chain)."""
        from langchain_chroma import Chroma

        return Chroma(
            client=self._client,
            collection_name=self._name,
            embedding_function=embeddings,
            collection_metadata={"hnsw:space": "cosine"},
        )

    @classmethod
    def persistent(cls, path: Path, collection: str = "jobs") -> "ChromaJobStore":
        import chromadb

        return cls(chromadb.PersistentClient(path=str(path)), collection)

    @classmethod
    def remote(
        cls, host: str, port: int, collection: str = "jobs", wait_seconds: int = 60
    ) -> "ChromaJobStore":
        """Connect to the Chroma server container, retrying while it boots."""
        import time

        import chromadb

        deadline = time.monotonic() + wait_seconds
        while True:
            try:
                client = chromadb.HttpClient(host=host, port=port)
                client.heartbeat()
                return cls(client, collection)
            except Exception as exc:
                if time.monotonic() > deadline:
                    raise RuntimeError(f"Chroma at {host}:{port} not reachable: {exc}") from exc
                log.info("Waiting for Chroma at %s:%s ...", host, port)
                time.sleep(2)

    @classmethod
    def from_settings(cls, s) -> "ChromaJobStore":
        if s.chroma_host:
            return cls.remote(s.chroma_host, s.chroma_port, s.chroma_collection)
        return cls.persistent(s.chroma_path, s.chroma_collection)

    def count(self) -> int:
        return self._col.count()

    def add_jobs(self, ids, embeddings, documents, metadatas, batch: int = 2000) -> None:
        for i in range(0, len(ids), batch):  # upsert -> re-running ingestion is safe
            s = slice(i, i + batch)
            self._col.upsert(
                ids=ids[s],
                embeddings=[list(map(float, e)) for e in embeddings[s]],
                documents=documents[s],
                metadatas=metadatas[s],
            )

    def query(self, embedding, k: int = 5) -> list[RetrievedJob]:
        n = self.count()
        if n == 0:
            return []
        res = self._col.query(
            query_embeddings=[list(map(float, embedding))],
            n_results=min(k, n),
            include=["documents", "metadatas", "distances"],
        )
        return [
            RetrievedJob(
                id=i,
                title=m.get("title", ""),
                category=m.get("category", ""),
                text=d,
                similarity=round(max(0.0, 1.0 - dist), 4),  # cosine distance -> similarity
            )
            for i, d, m, dist in zip(
                res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0], strict=True
            )
        ]


def ingest_jobs(store: ChromaJobStore, jobs_csv: Path, embeddings_npy: Path, embedder=None) -> int:
    """Load jobs_tokenized.csv + jobs_embeddings.npy (row i <-> vector i) into Chroma."""
    import pandas as pd

    jobs = pd.read_csv(jobs_csv, usecols=["title", "description", "matched_category"]).fillna("")
    if Path(embeddings_npy).exists():
        vectors = np.load(embeddings_npy)
    elif embedder is not None:
        log.warning("%s not found; re-encoding %d postings", embeddings_npy, len(jobs))
        vectors = embedder.encode(jobs["description"].tolist())
    else:
        raise FileNotFoundError(embeddings_npy)
    if len(vectors) != len(jobs):
        raise ValueError(
            f"{len(vectors)} vectors but {len(jobs)} job rows; were they built from the same CSV?"
        )

    store.add_jobs(
        ids=[str(i) for i in range(len(jobs))],
        embeddings=vectors,
        documents=[d[:1500] for d in jobs["description"]],
        metadatas=[
            {"title": t, "category": c} for t, c in zip(jobs["title"], jobs["matched_category"], strict=True)
        ],
    )
    return len(jobs)


def find_job_files(ml_dir: Path) -> tuple[Path, Path] | None:
    """Prefer the full dataset (ml/data); fall back to the committed demo sample (ml/sample)."""
    for sub in ("data", "sample"):
        csv, npy = ml_dir / sub / "jobs_tokenized.csv", ml_dir / sub / "jobs_embeddings.npy"
        if csv.exists():
            return csv, npy
    return None


def ensure_ingested(store: ChromaJobStore, ml_dir: Path, embedder=None) -> None:
    if store.count() > 0:
        return
    found = find_job_files(ml_dir)
    if found is None:
        log.warning(
            "Vector store is empty and no job files in %s/{data,sample}; /ask has no retrieval context",
            ml_dir,
        )
        return
    log.info("Vector store empty; ingesting %s ...", found[0])
    log.info("Ingested %d postings", ingest_jobs(store, found[0], found[1], embedder))
