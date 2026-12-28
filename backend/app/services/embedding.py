from typing import Protocol

import numpy as np


class Embedder(Protocol):
    def encode(self, texts: list[str]) -> np.ndarray: ...


class SentenceTransformerEmbedder:
    """Same model as notebook 05 so query vectors live in the same space as the stored job vectors."""

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer  # heavy import, kept lazy

        self._model = SentenceTransformer(model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        return self._model.encode(texts, normalize_embeddings=True)
