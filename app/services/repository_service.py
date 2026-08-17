"""
app/services/repository_service.py — Repository synchronization service.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.github.sync import RepositorySyncer
from app.models.repository import Repository
from app.rag.indexer import IncrementalIndexer
from app.schemas.sync import SyncResponse
from app.utils.logging import get_logger

logger = get_logger(__name__)


class RepositoryService:
    """Handles repository sync and incremental embedding updates."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._syncer = RepositorySyncer()
        self._indexer = IncrementalIndexer()

    async def sync(self, repo_full_name: str) -> SyncResponse:
        """Sync a repository and update embeddings."""
        repo = await self._db.scalar(
            select(Repository).where(Repository.full_name == repo_full_name)
        )
        if not repo:
            return SyncResponse(
                status="error",
                repo_full_name=repo_full_name,
                message=f"Repository {repo_full_name} not found in database",
            )

        prev_sha = repo.last_commit_sha or ""
        local_path, current_sha = self._syncer.sync(
            clone_url=repo.clone_url,
            repo_full_name=repo.full_name,
            branch=repo.default_branch,
        )

        repo.local_path = str(local_path)
        repo.last_commit_sha = current_sha

        if prev_sha and prev_sha != current_sha:
            changed_files = self._syncer.get_changed_files(
                repo.full_name, prev_sha, current_sha
            )
            if changed_files:
                indexed = await self._indexer.index_files(
                    repo_full_name=repo.full_name,
                    repo_local_path=str(local_path),
                    changed_files=changed_files,
                    commit_sha=current_sha,
                )
                logger.info("Incremental indexing", repo=repo_full_name, chunks=indexed)

        from datetime import UTC, datetime
        repo.last_synced_at = datetime.now(UTC)
        await self._db.commit()

        return SyncResponse(
            status="success",
            repo_full_name=repo_full_name,
            message=f"Synced to {current_sha[:7]}",
        )
