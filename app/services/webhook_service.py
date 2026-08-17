"""
app/services/webhook_service.py — Webhook processing service.
Handles GitHub webhook event processing and triggers the review pipeline.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.engine import async_session_factory
from app.github.webhook_parser import WebhookPayload
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.utils.logging import get_logger
from app.workers import tasks as celery_tasks

logger = get_logger(__name__)


class WebhookService:
    """Processes incoming GitHub webhook events."""

    async def process_webhook(
        self,
        payload: dict[str, Any],
        event: str | None,
        delivery: str | None,
    ) -> None:
        """
        Process a GitHub pull_request webhook event.

        1. Parse the payload.
        2. Store/update repository and PR in DB.
        3. Enqueue review pipeline task.
        """
        try:
            parsed = WebhookPayload(payload)
            logger.info(
                "Processing webhook",
                action=parsed.action,
                pr=parsed.pr_number,
                repo=parsed.repo_full_name,
                delivery=delivery,
            )

            if not parsed.is_relevant():
                logger.info("Ignoring irrelevant action", action=parsed.action)
                return

            async with async_session_factory() as db:
                repo = await self._get_or_create_repository(db, parsed)
                pr = await self._get_or_create_pull_request(db, parsed, repo)
                await db.commit()

                # Enqueue Celery task
                celery_tasks.run_review_pipeline.delay(
                    review_pr_id=str(pr.id),
                    repo_full_name=parsed.repo_full_name,
                    pr_number=parsed.pr_number,
                )
                logger.info("Review pipeline enqueued", pr_id=str(pr.id))

        except Exception as exc:
            logger.error("Webhook processing failed", error=str(exc), delivery=delivery)

    async def _get_or_create_repository(
        self,
        db: AsyncSession,
        parsed: WebhookPayload,
    ) -> Repository:
        """Get or create a repository record."""
        repo = await db.scalar(
            select(Repository).where(Repository.github_id == parsed.github_repo_id)
        )
        if not repo:
            repo = Repository(
                github_id=parsed.github_repo_id,
                full_name=parsed.repo_full_name,
                name=parsed.repo_name,
                owner=parsed.repo_owner,
                clone_url=parsed.clone_url,
                default_branch=parsed.default_branch,
                language=parsed.language,
            )
            db.add(repo)
            await db.flush()
            logger.info("Created repository", full_name=parsed.repo_full_name)
        return repo

    async def _get_or_create_pull_request(
        self,
        db: AsyncSession,
        parsed: WebhookPayload,
        repo: Repository,
    ) -> PullRequest:
        """Get or create a pull request record."""
        from sqlalchemy import and_
        pr = await db.scalar(
            select(PullRequest).where(
                and_(
                    PullRequest.repository_id == repo.id,
                    PullRequest.github_pr_number == parsed.pr_number,
                )
            )
        )
        if not pr:
            pr = PullRequest(
                repository_id=repo.id,
                github_pr_number=parsed.pr_number,
                title=parsed.pr_title,
                description=parsed.pr_body,
                author=parsed.pr_author,
                head_branch=parsed.head_branch,
                base_branch=parsed.base_branch,
                head_sha=parsed.head_sha,
                base_sha=parsed.base_sha,
                github_pr_url=parsed.pr_url,
                diff_url=parsed.diff_url,
                changed_files_count=parsed.changed_files,
            )
            db.add(pr)
            await db.flush()
        else:
            # Update SHA on synchronize
            pr.head_sha = parsed.head_sha
            pr.review_status = "pending"

        return pr
