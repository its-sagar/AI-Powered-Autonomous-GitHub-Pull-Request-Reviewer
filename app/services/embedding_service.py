"""
app/services/embedding_service.py — Manage ChromaDB collections and vector search.
"""
from __future__ import annotations

import chromadb
from chromadb import HttpClient

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class EmbeddingService:
    """Service to manage vector collections and embeddings."""

    def __init__(self) -> None:
        self._settings = get_settings()

    def get_client(self) -> HttpClient:
        return chromadb.HttpClient(
            host=self._settings.chroma_host,
            port=self._settings.chroma_port,
        )

    def list_collections(self) -> list[str]:
        """List all ChromaDB collections."""
        client = self.get_client()
        try:
            collections = client.list_collections()
            return [c.name for c in collections]
        except Exception as exc:
            logger.error("Failed to list collections", error=str(exc))
            return []

    def get_collection_stats(self, collection_name: str) -> dict[str, int]:
        """Get stats for a specific collection."""
        client = self.get_client()
        try:
            col = client.get_collection(collection_name)
            return {"count": col.count()}
        except Exception as exc:
            logger.error("Failed to get collection stats", error=str(exc))
            return {"count": 0}
