"""
app/embeddings/bge.py — BAAI BGE local embedding provider.
"""
from __future__ import annotations

from app.config import get_settings
from app.embeddings.base import BaseEmbeddingProvider


class BGEEmbeddingProvider(BaseEmbeddingProvider):
    """BAAI BGE local embedding model (sentence-transformers)."""

    def __init__(self) -> None:
        settings = get_settings()
        from sentence_transformers import SentenceTransformer  # lazy import
        self._model_name_str = settings.embedding_model or "BAAI/bge-small-en-v1.5"
        self._model = SentenceTransformer(self._model_name_str)
        self._dimension = self._model.get_sentence_embedding_dimension() or 384

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return self._model_name_str

    async def embed(self, text: str) -> list[float]:
        embedding = self._model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        embeddings = self._model.encode(texts, normalize_embeddings=True)
        return [e.tolist() for e in embeddings]
