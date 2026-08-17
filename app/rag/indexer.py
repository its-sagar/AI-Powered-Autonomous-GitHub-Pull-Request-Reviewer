"""
app/rag/indexer.py — Incremental vector indexing service.

Never regenerates the entire repository.
Only processes changed files (added, modified, deleted, renamed).
"""
from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Any

import chromadb
from chromadb import HttpClient

from app.config import get_settings
from app.embeddings.factory import get_embedding_provider
from app.rag.chunker import CodeChunk, chunk_file
from app.utils.logging import get_logger

logger = get_logger(__name__)


def _get_chroma_client() -> HttpClient:
    settings = get_settings()
    return chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)


def _get_collection_name(repo_full_name: str) -> str:
    settings = get_settings()
    safe = repo_full_name.replace("/", "_").replace("-", "_")
    return f"{settings.chroma_collection_prefix}_{safe}"


class IncrementalIndexer:
    """
    Handles incremental vector indexing for code repositories.

    Workflow:
    1. Receive list of changed files.
    2. Delete old vectors for those files.
    3. Generate embeddings only for modified chunks.
    4. Insert new vectors with full metadata.
    """

    def __init__(self) -> None:
        self._embedding_provider = get_embedding_provider()

    async def index_files(
        self,
        repo_full_name: str,
        repo_local_path: str,
        changed_files: list[dict[str, str]],
        commit_sha: str,
    ) -> int:
        """
        Incrementally index changed files.

        Args:
            repo_full_name: GitHub repository full name.
            repo_local_path: Local path to the cloned repository.
            changed_files: List of {"status": "M|A|D|R", "path": "..."}.
            commit_sha: Current commit SHA.

        Returns:
            Number of chunks indexed.
        """
        client = _get_chroma_client()
        collection_name = _get_collection_name(repo_full_name)
        collection = client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        total_indexed = 0
        repo_path = Path(repo_local_path)

        for file_info in changed_files:
            status = file_info["status"]
            file_path = file_info["path"]

            # Delete old vectors for this file
            await self._delete_file_vectors(collection, file_path)

            # Skip deleted files
            if status == "D":
                logger.info("Deleted file vectors", file=file_path)
                continue

            # Read file content
            full_path = repo_path / file_path
            if not full_path.exists() or not full_path.is_file():
                continue

            try:
                content = full_path.read_text(encoding="utf-8", errors="ignore")
            except Exception as exc:
                logger.warning("Could not read file", file=file_path, error=str(exc))
                continue

            # Chunk and embed
            chunks = chunk_file(file_path, content)
            if not chunks:
                continue

            indexed = await self._index_chunks(
                collection=collection,
                chunks=chunks,
                repo_full_name=repo_full_name,
                commit_sha=commit_sha,
            )
            total_indexed += indexed
            logger.info("Indexed file", file=file_path, chunks=indexed)

        return total_indexed

    async def _delete_file_vectors(
        self,
        collection: Any,
        file_path: str,
    ) -> None:
        """Delete all vectors for a specific file."""
        try:
            results = collection.get(where={"file_path": file_path})
            if results and results.get("ids"):
                collection.delete(ids=results["ids"])
        except Exception as exc:
            logger.warning("Failed to delete old vectors", file=file_path, error=str(exc))

    async def _index_chunks(
        self,
        collection: Any,
        chunks: list[CodeChunk],
        repo_full_name: str,
        commit_sha: str,
    ) -> int:
        """Generate embeddings and store chunks in ChromaDB."""
        texts = [chunk.content for chunk in chunks]
        embeddings = await self._embedding_provider.embed_batch(texts)

        ids = []
        documents = []
        metadatas = []
        embeds = []

        for chunk, embedding in zip(chunks, embeddings):
            chunk_id = (
                f"{repo_full_name}::{chunk.file_path}::{chunk.chunk_index}::{chunk.content_hash}"
            )
            chunk_id_hash = hashlib.sha256(chunk_id.encode()).hexdigest()

            ids.append(chunk_id_hash)
            documents.append(chunk.content)
            metadatas.append({
                "repository": repo_full_name,
                "file_path": chunk.file_path,
                "chunk_index": chunk.chunk_index,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "commit": commit_sha[:7],
                "hash": chunk.content_hash,
                "embedding_model": self._embedding_provider.model_name,
                "language": chunk.language,
            })
            embeds.append(embedding)

        if ids:
            collection.upsert(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeds)

        return len(ids)
