"""Put everything the deployed API needs into backend/model/. Run from backend/:

    python -m scripts.build_model

Copies the trained files from ../ml and embeds a sample of ../ml/data/jobs_tokenized.csv with Gemini.
"""

import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np
import openai
import pandas as pd

from app.config import get_settings
from app.services.embedding import GeminiEmbedder

FILES = (
    "skills_vocab.json",
    "tfidf_vectorizer_classifier.pkl",
    "xgboost_classifier_smote.pkl",
    "label_encoder.pkl",
)


def encode_with_retry(embedder, texts):
    for attempt in range(6):
        try:
            return embedder.encode(texts)
        except openai.RateLimitError:
            wait = 30 * (attempt + 1)
            print(f"Rate limit reached, waiting {wait}s ...")
            time.sleep(wait)
    raise SystemExit("Still rate limited. Try again later or use a smaller --per-category.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ml-dir", type=Path, default=Path("../ml"))
    ap.add_argument("--per-category", type=int, default=15)
    a = ap.parse_args()
    s = get_settings()
    out = Path("model")  # fixed, so an old ML_DIR in .env cannot redirect it
    out.mkdir(exist_ok=True)

    for name in FILES:
        shutil.copy(a.ml_dir / name, out / name)

    jobs = pd.read_csv(
        a.ml_dir / "data" / "jobs_tokenized.csv", usecols=["title", "description", "matched_category"]
    ).fillna("")
    jobs = jobs.sample(frac=1, random_state=42).groupby("matched_category").head(a.per_category)
    rows = [
        {"title": r.title, "category": r.matched_category, "text": r.description[:1500]}
        for r in jobs.itertuples()
    ]

    embedder = GeminiEmbedder(s.gemini_api_key, s.embedding_model, s.embedding_dimensions)
    vectors = []
    for i in range(0, len(rows), 20):
        vectors.extend(encode_with_retry(embedder, [r["text"] for r in rows[i : i + 20]]))
        print(f"Embedded {len(vectors)}/{len(rows)}")
        time.sleep(15)  # stay under the free tier's per-minute limit

    (out / "jobs.json").write_text(json.dumps(rows), encoding="utf-8")
    np.save(out / "jobs.npy", np.array(vectors, dtype=np.float32))
    print(f"Done: {len(rows)} postings written to {out}/")
