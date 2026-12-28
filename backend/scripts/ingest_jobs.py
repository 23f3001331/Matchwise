"""One-off / manual ingestion:  python -m scripts.ingest_jobs"""

from app.config import get_settings
from app.services.embedding import SentenceTransformerEmbedder
from app.services.store import ChromaJobStore, find_job_files, ingest_jobs

if __name__ == "__main__":
    s = get_settings()
    store = ChromaJobStore.from_settings(s)
    files = find_job_files(s.ml_dir)
    if files is None:
        raise SystemExit(f"No job files found in {s.ml_dir}/data or {s.ml_dir}/sample")
    n = ingest_jobs(store, *files, embedder=SentenceTransformerEmbedder(s.embedding_model))
    print(f"Ingested {n} postings; collection now holds {store.count()}")
