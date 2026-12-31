from typing import Protocol

import numpy as np

from app.services.privacy import redact

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
MAX_CHARS = 6000  # the embedding model reads about 2,000 tokens; longer text is cut


class EmbeddingUnavailable(RuntimeError):
    pass


class Embedder(Protocol):
    def encode(self, texts: list[str]) -> np.ndarray: ...


class GeminiEmbedder:
    """Embeddings from the Gemini API, so no model has to be installed on the server."""

    def __init__(self, api_key: str | None, model: str, dimensions: int):
        self.model, self.dimensions = model, dimensions
        self._client = None
        if api_key:
            from openai import OpenAI

            self._client = OpenAI(api_key=api_key, base_url=GEMINI_BASE_URL, timeout=30, max_retries=2)

    def encode(self, texts: list[str]) -> np.ndarray:
        if self._client is None:
            raise EmbeddingUnavailable("GEMINI_API_KEY is not set, so matching is unavailable.")
        res = self._client.embeddings.create(
            model=self.model,
            input=[redact(t)[:MAX_CHARS] for t in texts],
            dimensions=self.dimensions,
            encoding_format="float",
        )
        vectors = np.array([d.embedding for d in res.data], dtype=np.float32)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.where(norms == 0, 1, norms)
