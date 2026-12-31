"""Truncation against chunking, on 3 postings per category. Embeddings are cached after the first run.

python -m scripts.eval_chunking
"""

import time
from pathlib import Path

import numpy as np
import pandas as pd

from app.config import get_settings
from app.services.embedding import GeminiEmbedder
from scripts.build_model import encode_with_retry


def chunks(text, size=800, overlap=100):
    return [text[i : i + size] for i in range(0, max(len(text) - overlap, 1), size - overlap)]


STRATEGIES = {
    "first 500 chars": lambda t: [t[:500]],
    "first 1500 chars (live)": lambda t: [t[:1500]],
    "first 6000 chars": lambda t: [t[:6000]],
    "800-char chunks": lambda t: chunks(t[:6000]),
}

jobs = pd.read_csv("../ml/data/jobs_tokenized.csv", usecols=["description", "matched_category"]).fillna("")
jobs = jobs.sample(frac=1, random_state=42).groupby("matched_category").head(3)
labels, texts = jobs.matched_category.to_numpy(), jobs.description.tolist()
s = get_settings()
embedder = GeminiEmbedder(s.gemini_api_key, s.embedding_model, s.embedding_dimensions)

for name, split in STRATEGIES.items():
    pieces = [split(t) for t in texts]
    owner = np.repeat(np.arange(len(texts)), [len(p) for p in pieces])
    flat = [c or "empty" for p in pieces for c in p]
    cache = Path(f".eval_{name.split()[1]}_{len(flat)}.npy")
    if cache.exists():
        vectors = np.load(cache)
    else:
        parts = []
        for i in range(0, len(flat), 20):
            parts.extend(encode_with_retry(embedder, flat[i : i + 20]))
            time.sleep(15)
        vectors = np.array(parts)
        np.save(cache, vectors)
    pair = vectors @ vectors.T
    # a document's score is its best matching pair of chunks
    starts = np.searchsorted(owner, np.arange(len(texts)))
    doc = np.maximum.reduceat(np.maximum.reduceat(pair, starts, axis=0), starts, axis=1)
    np.fill_diagonal(doc, -np.inf)
    order = np.argsort(-doc, axis=1)[:, :2]  # each posting has 2 others in its category
    print(f"{name:24} vectors={len(flat):<4} precision@2={(labels[order] == labels[:, None]).mean():.3f}")
