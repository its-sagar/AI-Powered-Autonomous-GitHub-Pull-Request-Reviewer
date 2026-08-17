"""
app/services/review_service.py — Orchestrates the full AI review pipeline.

This is the core service that coordinates:
1. Repository sync
2. Incremental embedding
3. Planner agent
4. Specialized agents (run concurrently)
5. Review aggregator
6. GitHub comment posting
7. HITL approval waiting
"""
from __future__ import annotations

import asyncio
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.aggregator.aggregator import ReviewAggregator
from app.agents.architecture.agent import ArchitectureAgent
from app.agents.bug.agent import BugAgent
from app.agents.performance.agent import PerformanceAgent
from app.agents.planner.agent import PlannerAgent
from app.agents.security.agent import SecurityAgent
from app.agents.style.agent import StyleAgent
from app.github.client import GitHubClient
from app.github.sync import RepositorySyncer
from app.models.pull_request import PullRequest
from app.models.review import Review
from app.models.review_finding import ReviewFinding
from app.rag.indexer import IncrementalIndexer
from app.schemas.review import ReviewResponse, FindingSchema
from app.utils.logging import get_logger
from app.websocket.manager import ws_manager

logger = get_logger(__name__)

AGENT_MAP = {
    "bug": BugAgent,
    "security": SecurityAgent,
    "performance": PerformanceAgent,
    "style": StyleAgent,
    "architecture": ArchitectureAgent,
}


class ReviewService:
    """Orchestrates the full multi-agent review pipeline."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._github = GitHubClient()
        self._syncer = RepositorySyncer()
        self._indexer = IncrementalIndexer()
        self._aggregator = ReviewAggregator()
        self._planner = PlannerAgent()

    async def trigger_review(
        self,
        repo_full_name: str,
        pr_number: int,
    ) -> uuid.UUID:
        """Trigger a manual review for a PR. Returns review ID."""
        from sqlalchemy import and_
        from app.models.repository import Repository

        pr = await self._db.scalar(
            select(PullRequest)
            .join(Repository)
            .where(
                and_(
                    Repository.full_name == repo_full_name,
                    PullRequest.github_pr_number == pr_number,
                )
            )
        )
        if not pr:
            raise ValueError(f"PR #{pr_number} not found for {repo_full_name}")

        review = Review(pull_request_id=pr.id, status="pending")
        self._db.add(review)
        await self._db.flush()
        return review.id

    async def run_pipeline(
        self,
        pr_id: uuid.UUID,
        repo_full_name: str,
        pr_number: int,
    ) -> None:
        """
        Execute the full review pipeline for a PR.
        Called by the Celery worker.
        """
        # Create review record
        pr = await self._db.scalar(select(PullRequest).where(PullRequest.id == pr_id))
        if not pr:
            logger.error("PullRequest not found", pr_id=str(pr_id))
            return

        review = Review(pull_request_id=pr_id, status="running")
        self._db.add(review)
        await self._db.flush()
        review_id = str(review.id)

        try:
            # ── Step 1: Sync repository ─────────────────────────
            await ws_manager.send_event(review_id, "repository_synced", "Syncing repository...")
            from app.models.repository import Repository
            repo = await self._db.scalar(
                select(Repository).where(Repository.id == pr.repository_id)
            )
            if not repo:
                raise ValueError("Repository not found")

            local_path, current_sha = self._syncer.sync(
                clone_url=repo.clone_url,
                repo_full_name=repo.full_name,
                branch=repo.default_branch,
            )

            # ── Step 2: Incremental embedding ───────────────────
            await ws_manager.send_event(review_id, "generating_embeddings", "Updating vector index...")
            changed_files_meta = self._syncer.get_changed_files(
                repo.full_name,
                pr.base_sha,
                pr.head_sha,
            )
            if changed_files_meta:
                indexed = await self._indexer.index_files(
                    repo_full_name=repo.full_name,
                    repo_local_path=str(local_path),
                    changed_files=changed_files_meta,
                    commit_sha=current_sha,
                )
                logger.info("Indexed chunks", count=indexed)
            await ws_manager.send_event(review_id, "embeddings_complete", "Vector index updated")

            # ── Step 3: Get PR diff and files ───────────────────
            pr_files = self._github.get_pr_files(repo.full_name, pr.github_pr_number)
            diff = self._github.get_pr_diff(repo.full_name, pr.github_pr_number)

            # ── Step 4: Planner ─────────────────────────────────
            await ws_manager.send_event(review_id, "planner_running", "Planning review...")
            plan = await self._planner.create_plan(diff, pr_files, repo.full_name)
            review.review_plan = plan
            agents_to_run = plan.get("agents", list(AGENT_MAP.keys()))
            focus_areas = plan.get("focus_areas", {})
            await ws_manager.send_event(review_id, "planner_complete", f"Running {len(agents_to_run)} agents")

            # ── Step 5: Run agents concurrently ─────────────────
            agent_tasks = []
            for agent_name in agents_to_run:
                agent_cls = AGENT_MAP.get(agent_name)
                if not agent_cls:
                    continue
                await ws_manager.send_event(
                    review_id, f"{agent_name}_review_running", f"Running {agent_name} agent..."
                )
                agent = agent_cls()
                task = agent.analyze(
                    diff=diff,
                    changed_files=pr_files,
                    repo_full_name=repo.full_name,
                    focus_areas=focus_areas.get(agent_name),
                )
                agent_tasks.append(task)

            results = await asyncio.gather(*agent_tasks, return_exceptions=True)
            all_findings = []
            for result in results:
                if isinstance(result, list):
                    all_findings.extend(result)
                elif isinstance(result, Exception):
                    logger.error("Agent failed", error=str(result))

            # ── Step 6: Aggregate ────────────────────────────────
            aggregated = self._aggregator.aggregate(all_findings)

            # ── Step 7: Persist findings ─────────────────────────
            for finding_data in aggregated["findings"]:
                finding = ReviewFinding(
                    review_id=review.id,
                    agent_type=finding_data["agent_type"],
                    severity=finding_data["severity"],
                    title=finding_data["title"],
                    description=finding_data["description"],
                    suggestion=finding_data.get("suggestion"),
                    file_path=finding_data.get("file_path"),
                    line_start=finding_data.get("line_start"),
                    line_end=finding_data.get("line_end"),
                    code_snippet=finding_data.get("code_snippet"),
                    confidence_score=finding_data.get("confidence", 1.0),
                )
                self._db.add(finding)

            # Update review record
            review.status = "completed"
            review.total_findings = aggregated["total_findings"]
            review.critical_count = aggregated["critical_count"]
            review.high_count = aggregated["high_count"]
            review.medium_count = aggregated["medium_count"]
            review.low_count = aggregated["low_count"]
            review.info_count = aggregated["info_count"]
            review.summary_report = aggregated["summary_report"]
            pr.review_status = "completed"

            await self._db.commit()

            # ── Step 8: Post GitHub review ───────────────────────
            try:
                github_review_id = self._github.create_pr_review(
                    repo_full_name=repo.full_name,
                    pr_number=pr.github_pr_number,
                    body=aggregated["summary_report"],
                    event="COMMENT",
                )
                review.github_review_id = github_review_id
                await self._db.commit()
            except Exception as exc:
                logger.warning("Failed to post GitHub review", error=str(exc))

            await ws_manager.send_event(
                review_id,
                "waiting_for_approval",
                f"Review complete. {aggregated['total_findings']} findings. Waiting for approval.",
                data={
                    "total_findings": aggregated["total_findings"],
                    "critical": aggregated["critical_count"],
                    "high": aggregated["high_count"],
                },
            )
            await ws_manager.send_event(review_id, "review_complete", "Review pipeline completed")

        except Exception as exc:
            logger.error("Review pipeline failed", error=str(exc), review_id=review_id)
            review.status = "failed"
            review.error_message = str(exc)
            await self._db.commit()
            await ws_manager.send_event(review_id, "error", f"Pipeline failed: {exc}")

    async def get_review(self, review_id: uuid.UUID) -> ReviewResponse | None:
        """Fetch a review with all findings."""
        review = await self._db.scalar(
            select(Review)
            .options(selectinload(Review.findings))
            .where(Review.id == review_id)
        )
        if not review:
            return None

        findings = [FindingSchema.model_validate(f) for f in review.findings]
        return ReviewResponse(
            id=review.id,
            pull_request_id=review.pull_request_id,
            status=review.status,
            llm_provider=review.llm_provider,
            llm_model=review.llm_model,
            total_findings=review.total_findings,
            critical_count=review.critical_count,
            high_count=review.high_count,
            medium_count=review.medium_count,
            low_count=review.low_count,
            info_count=review.info_count,
            summary_report=review.summary_report,
            findings=findings,
            created_at=review.created_at,
            updated_at=review.updated_at,
        )

    async def get_status(self, review_id: uuid.UUID) -> dict | None:
        """Get pipeline status for a review."""
        review = await self._db.scalar(
            select(Review).where(Review.id == review_id)
        )
        if not review:
            return None
        return {
            "review_id": str(review.id),
            "status": review.status,
            "total_findings": review.total_findings,
            "critical_count": review.critical_count,
            "high_count": review.high_count,
            "error_message": review.error_message,
        }
