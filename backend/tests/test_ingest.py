import uuid

import chromadb
import numpy as np
import pandas as pd
import pytest

from app.services.store import ChromaJobStore, ensure_ingested, ingest_jobs
from tests.conftest import FakeEmbedder


def _store():
    return ChromaJobStore(chromadb.EphemeralClient(), f"ing_{uuid.uuid4().hex}")


def _write(tmp_path, n_rows=3, n_vecs=3):
    (tmp_path / "data").mkdir()
    pd.DataFrame(
        {
            "title": ["A", "B", None][:n_rows],
            "description": ["python sql", "nursing care", "java"][:n_rows],
            "matched_category": ["X", "Y", "Z"][:n_rows],
            "tokens": ["[]"] * n_rows,
        }
    ).to_csv(tmp_path / "data" / "jobs_tokenized.csv", index=False)
    np.save(tmp_path / "data" / "jobs_embeddings.npy", FakeEmbedder().encode(["a"] * n_vecs))


def test_ingest_loads_rows_and_is_idempotent(tmp_path):
    _write(tmp_path)
    s = _store()
    assert ingest_jobs(s, tmp_path / "data/jobs_tokenized.csv", tmp_path / "data/jobs_embeddings.npy") == 3
    ingest_jobs(s, tmp_path / "data/jobs_tokenized.csv", tmp_path / "data/jobs_embeddings.npy")
    assert s.count() == 3  # upsert, not duplicate


def test_ingest_rejects_misaligned_vectors(tmp_path):
    _write(tmp_path, n_rows=3, n_vecs=2)
    with pytest.raises(ValueError, match="same CSV"):
        ingest_jobs(_store(), tmp_path / "data/jobs_tokenized.csv", tmp_path / "data/jobs_embeddings.npy")


def test_ensure_ingested_skips_when_populated_and_tolerates_missing_files(tmp_path):
    s = _store()
    ensure_ingested(s, tmp_path)  # no files: warns, does not crash
    assert s.count() == 0
    _write(tmp_path)
    ensure_ingested(s, tmp_path)
    assert s.count() == 3


def test_sample_fallback_used_when_full_data_missing(tmp_path):
    from app.services.store import find_job_files

    assert find_job_files(tmp_path) is None
    (tmp_path / "sample").mkdir()
    pd.DataFrame({"title": ["A"], "description": ["x"], "matched_category": ["X"]}).to_csv(
        tmp_path / "sample" / "jobs_tokenized.csv", index=False
    )
    assert find_job_files(tmp_path)[0].parent.name == "sample"
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "jobs_tokenized.csv").write_text("title,description,matched_category\n")
    assert find_job_files(tmp_path)[0].parent.name == "data"  # full data wins over the sample


def test_make_sample_keeps_rows_and_vectors_aligned(tmp_path):
    import subprocess
    import sys

    (tmp_path / "data").mkdir()
    n = 60
    pd.DataFrame(
        {
            "title": [f"t{i}" for i in range(n)],
            "description": [f"d{i}" for i in range(n)],
            "matched_category": ["A" if i % 2 else "B" for i in range(n)],
        }
    ).to_csv(tmp_path / "data" / "jobs_tokenized.csv", index=False)
    np.save(tmp_path / "data" / "jobs_embeddings.npy", np.arange(n)[:, None] * np.ones((1, 4)))
    subprocess.run(
        [sys.executable, "-m", "scripts.make_sample", "--ml-dir", str(tmp_path), "--per-category", "5"],
        check=True,
        capture_output=True,
    )
    s = pd.read_csv(tmp_path / "sample" / "jobs_tokenized.csv")
    v = np.load(tmp_path / "sample" / "jobs_embeddings.npy")
    assert len(s) == len(v) == 10
    assert all(int(t[1:]) == int(row[0]) for t, row in zip(s["title"], v, strict=True))  # vector i == row i
