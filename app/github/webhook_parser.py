"""
app/github/webhook_parser.py — Parses GitHub webhook payloads.
"""
from __future__ import annotations

from typing import Any

from app.utils.logging import get_logger

logger = get_logger(__name__)


class WebhookPayload:
    """Parsed GitHub pull_request webhook event."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.action: str = payload.get("action", "")
        self.pr_number: int = payload.get("number", 0)

        pr = payload.get("pull_request", {})
        self.pr_title: str = pr.get("title", "")
        self.pr_body: str = pr.get("body", "") or ""
        self.pr_url: str = pr.get("html_url", "")
        self.pr_author: str = pr.get("user", {}).get("login", "")
        self.head_sha: str = pr.get("head", {}).get("sha", "")
        self.base_sha: str = pr.get("base", {}).get("sha", "")
        self.head_branch: str = pr.get("head", {}).get("ref", "")
        self.base_branch: str = pr.get("base", {}).get("ref", "")
        self.changed_files: int = pr.get("changed_files", 0)
        self.diff_url: str = pr.get("diff_url", "")

        repo = payload.get("repository", {})
        self.repo_full_name: str = repo.get("full_name", "")
        self.repo_name: str = repo.get("name", "")
        self.repo_owner: str = repo.get("owner", {}).get("login", "")
        self.clone_url: str = repo.get("clone_url", "")
        self.default_branch: str = repo.get("default_branch", "main")
        self.language: str | None = repo.get("language")
        self.github_repo_id: int = repo.get("id", 0)

    def is_relevant(self) -> bool:
        """Return True if this event should trigger a review."""
        return self.action in ("opened", "synchronize", "reopened")

    def __repr__(self) -> str:
        return f"<WebhookPayload action={self.action} pr=#{self.pr_number} repo={self.repo_full_name}>"
