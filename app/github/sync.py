"""
app/github/sync.py — Repository synchronization.
Clone-once, fetch/pull for subsequent syncs.
"""
from __future__ import annotations

import os
from pathlib import Path

import git
from git import GitCommandError, Repo

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class RepositorySyncer:
    """
    Manages local clones of GitHub repositories.

    Clones the repository only once.
    For subsequent events, runs git fetch + git pull.
    Never re-clones unless the local directory is missing.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self.base_dir = Path(settings.repos_base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def get_local_path(self, repo_full_name: str) -> Path:
        """Return the local path for a repository."""
        safe_name = repo_full_name.replace("/", "__")
        return self.base_dir / safe_name

    def sync(self, clone_url: str, repo_full_name: str, branch: str = "main") -> tuple[Path, str]:
        """
        Sync a repository. Clone if not present, pull if already cloned.

        Returns:
            Tuple of (local_path, current_commit_sha).
        """
        local_path = self.get_local_path(repo_full_name)
        settings = get_settings()

        # Inject token into clone URL for authentication
        if settings.github_token:
            authenticated_url = clone_url.replace(
                "https://",
                f"https://{settings.github_token}@",
            )
        else:
            authenticated_url = clone_url

        if local_path.exists() and (local_path / ".git").exists():
            logger.info("Pulling existing repository", path=str(local_path))
            repo = Repo(local_path)
            origin = repo.remotes.origin
            origin.fetch()
            repo.git.checkout(branch)
            origin.pull(branch)
        else:
            logger.info("Cloning repository", url=clone_url, path=str(local_path))
            local_path.mkdir(parents=True, exist_ok=True)
            git.Repo.clone_from(authenticated_url, local_path, branch=branch, depth=0)

        repo = Repo(local_path)
        current_sha = repo.head.commit.hexsha
        logger.info("Repository synced", sha=current_sha, path=str(local_path))
        return local_path, current_sha

    def get_changed_files(
        self,
        repo_full_name: str,
        from_sha: str,
        to_sha: str,
    ) -> list[dict[str, str]]:
        """
        Get list of files changed between two commits.

        Returns list of dicts with 'path' and 'status' (A/M/D/R).
        """
        local_path = self.get_local_path(repo_full_name)
        if not local_path.exists():
            return []

        repo = Repo(local_path)
        try:
            diff = repo.git.diff("--name-status", from_sha, to_sha)
            changed = []
            for line in diff.strip().splitlines():
                if not line:
                    continue
                parts = line.split("\t", 1)
                if len(parts) == 2:
                    status, path = parts
                    changed.append({"status": status[0], "path": path})
            return changed
        except GitCommandError as exc:
            logger.error("Failed to diff commits", error=str(exc))
            return []
