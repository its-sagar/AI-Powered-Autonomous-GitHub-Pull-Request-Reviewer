"""
app/github/client.py — GitHub API client wrapping PyGithub.
Supports all operations required by the system.
"""
from __future__ import annotations

from typing import Any

from github import Auth, Github, GithubException
from github.PullRequest import PullRequest as GHPullRequest
from github.Repository import Repository as GHRepository

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class GitHubClient:
    """
    Wraps PyGithub to provide all required GitHub operations.
    Never auto-merges. All merge/push actions require explicit invocation.
    """

    def __init__(self) -> None:
        settings = get_settings()
        auth = Auth.Token(settings.github_token)
        self._github = Github(auth=auth)

    def get_repository(self, full_name: str) -> GHRepository:
        """Get a GitHub repository by full name (owner/repo)."""
        return self._github.get_repo(full_name)

    def get_pull_request(self, repo_full_name: str, pr_number: int) -> GHPullRequest:
        """Get a specific pull request."""
        repo = self.get_repository(repo_full_name)
        return repo.get_pull(pr_number)

    def get_pr_files(self, repo_full_name: str, pr_number: int) -> list[dict[str, Any]]:
        """Get list of changed files in a PR."""
        pr = self.get_pull_request(repo_full_name, pr_number)
        files = []
        for f in pr.get_files():
            files.append({
                "filename": f.filename,
                "status": f.status,  # added | removed | modified | renamed
                "additions": f.additions,
                "deletions": f.deletions,
                "patch": f.patch,
                "blob_url": f.blob_url,
                "raw_url": f.raw_url,
                "sha": f.sha,
            })
        return files

    def get_pr_diff(self, repo_full_name: str, pr_number: int) -> str:
        """Get the unified diff for a PR."""
        pr = self.get_pull_request(repo_full_name, pr_number)
        files = self.get_pr_files(repo_full_name, pr_number)
        diff_lines = []
        for f in files:
            if f.get("patch"):
                diff_lines.append(f"--- a/{f['filename']}")
                diff_lines.append(f"+++ b/{f['filename']}")
                diff_lines.append(f["patch"])
        return "\n".join(diff_lines)

    def create_review_comment(
        self,
        repo_full_name: str,
        pr_number: int,
        body: str,
        commit_sha: str,
        file_path: str,
        line: int,
    ) -> None:
        """Create an inline review comment on a specific line."""
        pr = self.get_pull_request(repo_full_name, pr_number)
        repo = self.get_repository(repo_full_name)
        commit = repo.get_commit(commit_sha)
        pr.create_review_comment(
            body=body,
            commit=commit,
            path=file_path,
            line=line,
        )

    def create_pr_review(
        self,
        repo_full_name: str,
        pr_number: int,
        body: str,
        event: str = "COMMENT",
    ) -> int:
        """
        Create a PR-level review.

        Args:
            event: APPROVE | REQUEST_CHANGES | COMMENT
        Returns:
            GitHub review ID.
        """
        pr = self.get_pull_request(repo_full_name, pr_number)
        review = pr.create_review(body=body, event=event)
        return review.id

    def create_branch(self, repo_full_name: str, branch_name: str, from_sha: str) -> None:
        """Create a new branch from a given commit SHA."""
        repo = self.get_repository(repo_full_name)
        repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=from_sha)
        logger.info("Created branch", repo=repo_full_name, branch=branch_name)

    def commit_file(
        self,
        repo_full_name: str,
        branch: str,
        file_path: str,
        content: str,
        message: str,
    ) -> None:
        """Create or update a file on a branch."""
        repo = self.get_repository(repo_full_name)
        try:
            existing = repo.get_contents(file_path, ref=branch)
            repo.update_file(
                path=file_path,
                message=message,
                content=content,
                sha=existing.sha,  # type: ignore[union-attr]
                branch=branch,
            )
        except GithubException:
            repo.create_file(
                path=file_path,
                message=message,
                content=content,
                branch=branch,
            )

    def create_pull_request(
        self,
        repo_full_name: str,
        title: str,
        body: str,
        head_branch: str,
        base_branch: str,
    ) -> tuple[int, str]:
        """
        Create a Pull Request. NEVER merges automatically.

        Returns:
            Tuple of (pr_number, pr_url).
        """
        repo = self.get_repository(repo_full_name)
        pr = repo.create_pull(
            title=title,
            body=body,
            head=head_branch,
            base=base_branch,
        )
        logger.info(
            "Created fix PR",
            repo=repo_full_name,
            pr_number=pr.number,
            url=pr.html_url,
        )
        return pr.number, pr.html_url

    def get_default_branch_sha(self, repo_full_name: str) -> str:
        """Get the HEAD SHA of the default branch."""
        repo = self.get_repository(repo_full_name)
        branch = repo.get_branch(repo.default_branch)
        return branch.commit.sha
