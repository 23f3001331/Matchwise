import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


def _clip(x: float) -> float:
    return round(float(np.clip(x, 0.0, 1.0)), 4)


def tfidf_score(vectorizer, resume_text: str, jd_text: str) -> float:
    m = vectorizer.transform([resume_text, jd_text])
    return _clip(cosine_similarity(m[0], m[1])[0, 0])


def embedding_score(embedder, resume_text: str, jd_text: str) -> float:
    a, b = embedder.encode([resume_text, jd_text])
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return _clip(float(a @ b) / denom) if denom else 0.0
