"""
app/embeddings/factory.py — Embedding provider factory.
"""
from __future__ import annotations

from app.config import get_settings
from app.embeddings.base import BaseEmbeddingProvider


def get_embedding_provider(provider: str | None = None) -> BaseEmbeddingProvider:
    """
    Return an embedding provider instance based on configuration.

    Args:
        provider: Override the configured provider (gemini | openai | bge).
    """
    settings = get_settings()
    resolved = provider or settings.embedding_provider

    if resolved == "gemini":
        from app.embeddings.gemini import GeminiEmbeddingProvider
        return GeminiEmbeddingProvider()

    if resolved == "openai":
        from app.embeddings.openai import OpenAIEmbeddingProvider
        return OpenAIEmbeddingProvider()

    if resolved == "bge":
        from app.embeddings.bge import BGEEmbeddingProvider
        return BGEEmbeddingProvider()

    raise ValueError(f"Unsupported embedding provider: {resolved}")
