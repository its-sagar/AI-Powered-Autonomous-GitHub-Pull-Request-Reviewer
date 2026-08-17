"""
app/workers/tasks.py — Celery task definitions for async pipeline execution.
"""
from __future__ import annotations

import asyncio
import uuid

from app.workers.celery_app import celery_app
from app.utils.logging import get_logger

logger = get_logger(__name__)


def _run_async(coro):
    """Run an async coroutine from a sync Celery task."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    name="app.workers.tasks.run_review_pipeline",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    queue="reviews",
)
def run_review_pipeline(
    self,
    review_pr_id: str,
    repo_full_name: str,
    pr_number: int,
) -> dict:
    """Celery task: run the full multi-agent review pipeline."""
    logger.info("Starting review pipeline task", pr_id=review_pr_id, repo=repo_full_name)
    try:
        async def _inner():
            from app.database.engine import async_session_factory
            from app.services.review_service import ReviewService
            async with async_session_factory() as db:
                service = ReviewService(db)
                await service.run_pipeline(
                    pr_id=uuid.UUID(review_pr_id),
                    repo_full_name=repo_full_name,
                    pr_number=pr_number,
                )
        _run_async(_inner())
        return {"status": "completed", "pr_id": review_pr_id}
    except Exception as exc:
        logger.error("Review pipeline task failed", error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(
    name="app.workers.tasks.run_fix_generation",
    bind=True,
    max_retries=2,
    queue="fixes",
)
def run_fix_generation(self, review_id: str) -> dict:
    """Celery task: generate fix patches for a review."""
    logger.info("Starting fix generation task", review_id=review_id)
    try:
        async def _inner():
            from app.database.engine import async_session_factory
            from app.services.fix_service import FixService
            async with async_session_factory() as db:
                service = FixService(db)
                result = await service.generate_fix(uuid.UUID(review_id))
                return {"fix_id": str(result.fix_id)}
        return _run_async(_inner())
    except Exception as exc:
        logger.error("Fix generation task failed", error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(
    name="app.workers.tasks.run_tests",
    bind=True,
    max_retries=1,
    queue="tests",
)
def run_tests(self, review_id: str) -> dict:
    """Celery task: run tests for a generated fix."""
    logger.info("Starting test run task", review_id=review_id)
    try:
        async def _inner():
            from app.database.engine import async_session_factory
            from app.services.fix_service import FixService
            from app.models.fix import Fix
            from sqlalchemy import select
            async with async_session_factory() as db:
                # Find the latest fix for this review
                fix = await db.scalar(
                    select(Fix)
                    .where(Fix.review_id == uuid.UUID(review_id))
                    .order_by(Fix.created_at.desc())
                )
                if not fix:
                    return {"status": "no_fix"}
                service = FixService(db)
                result = await service.run_tests(fix.id)
                return {"test_run_id": str(result.test_run_id), "status": result.status}
        return _run_async(_inner())
    except Exception as exc:
        logger.error("Test run task failed", error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(
    name="app.workers.tasks.run_create_pr",
    bind=True,
    max_retries=2,
    queue="fixes",
)
def run_create_pr(self, review_id: str) -> dict:
    """Celery task: create a fix Pull Request on GitHub."""
    logger.info("Starting PR creation task", review_id=review_id)
    try:
        async def _inner():
            from app.database.engine import async_session_factory
            from app.services.fix_service import FixService
            from app.models.fix import Fix
            from sqlalchemy import select
            async with async_session_factory() as db:
                fix = await db.scalar(
                    select(Fix)
                    .where(Fix.review_id == uuid.UUID(review_id))
                    .order_by(Fix.created_at.desc())
                )
                if not fix:
                    return {"status": "no_fix"}
                service = FixService(db)
                result = await service.create_fix_pr(fix.id)
                return {"pr_url": result.pr_url, "pr_number": result.pr_number}
        return _run_async(_inner())
    except Exception as exc:
        logger.error("PR creation task failed", error=str(exc))
        raise self.retry(exc=exc)
