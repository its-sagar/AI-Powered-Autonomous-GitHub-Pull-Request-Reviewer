"""
app/rag/retriever.py — Vector retrieval for RAG context.

Retrieves the most relevant code chunks for a given query.
Never sends the entire repository to the LLM.
"""
from __future__ import annotations

from typing import Any

import chromadb
from chromadb import HttpClient

from app.config import get_settings
from app.embeddings.factory import get_embedding_provider
from app.utils.logging import get_logger

logger = get_logger(__name__)


def _get_chroma_client() -> HttpClient:
    settings = get_settings()
    return chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)


def _get_collection_name(repo_full_name: str) -> str:
    settings = get_settings()
    safe = repo_full_name.replace("/", "_").replace("-", "_")
    return f"{settings.chroma_collection_prefix}_{safe}"


class CodeRetriever:
    """
    Retrieves relevant code context for a query.

    Workflow:
    1. Embed the query.
    2. Search ChromaDB for top-K similar chunks.
    3. Return formatted context string.
    """

    def __init__(self) -> None:
        self._embedding_provider = get_embedding_provider()

    async def retrieve(
        self,
        repo_full_name: str,
        query: str,
        top_k: int = 10,
        file_filter: list[str] | None = None,
    ) -> str:
        """
        Retrieve relevant code context for a query.

        Args:
            repo_full_name: GitHub repository full name.
            query: The search query (e.g., code diff or finding description).
            top_k: Number of chunks to retrieve.
            file_filter: Optional list of file paths to filter results.

        Returns:
            Formatted context string with relevant code chunks.
        """
        try:
            client = _get_chroma_client()
            collection_name = _get_collection_name(repo_full_name)
            collection = client.get_or_create_collection(name=collection_name)

            query_embedding = await self._embedding_provider.embed(query)

            where: dict[str, Any] | None = None
            if file_filter:
                where = {"file_path": {"$in": file_filter}}

            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, 50),
                where=where,
                include=["documents", "metadatas", "distances"],
            )

            if not results or not results.get("documents") or not results["documents"][0]:
                return ""

            context_parts = []
            documents = results["documents"][0]
            metadatas = results["metadatas"][0]

            for doc, meta in zip(documents, metadatas):
                file_path = meta.get("file_path", "unknown")
                start_line = meta.get("start_line", 0)
                end_line = meta.get("end_line", 0)
                language = meta.get("language", "text")

                context_parts.append(
                    f"### {file_path} (lines {start_line}-{end_line})\n"
                    f"```{language}\n{doc}\n```"
                )

            return "\n\n".join(context_parts)

        except Exception as exc:
            logger.error("RAG retrieval failed", error=str(exc))
            return ""
