"""How often are a posting's nearest neighbours in the same job category? No API calls.

python -m scripts.eval_retrieval
"""

import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

jobs = json.loads(Path("model/jobs.json").read_text(encoding="utf-8"))
labels = np.array([j["category"] for j in jobs])
methods = {
    "gemini": np.load("model/jobs.npy"),
    "tfidf": TfidfVectorizer(stop_words="english").fit_transform([j["text"] for j in jobs]).toarray(),
}
scores = {name: v @ v.T for name, v in methods.items()}
scores["hybrid"] = (scores["gemini"] + scores["tfidf"]) / 2
for name, similarity in scores.items():
    similarity = similarity.copy()
    np.fill_diagonal(similarity, -np.inf)  # a posting must not retrieve itself
    order = np.argsort(-similarity, axis=1)
    for k in (1, 3, 5, 10):
        same = labels[order[:, :k]] == labels[:, None]
        print(f"{name:7} k={k:<2} precision={same.mean():.3f} hit_rate={same.any(axis=1).mean():.3f}")
chance = np.mean([(np.sum(labels == c) - 1) / (len(labels) - 1) for c in labels])
print(f"random  precision={chance:.3f}")
