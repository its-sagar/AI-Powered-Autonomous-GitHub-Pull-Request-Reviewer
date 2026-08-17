"""
app/api/analytics.py — Analytics and overview endpoints.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.review import Review
from app.models.review_finding import ReviewFinding
from app.models.pull_request import PullRequest
from app.models.repository import Repository

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
async def get_overview(db: AsyncSession = Depends(get_db)) -> dict:
    """Get aggregate statistics for the dashboard."""
    # Total repositories
    repo_count = await db.scalar(select(func.count(Repository.id)))

    # Total PRs reviewed
    pr_count = await db.scalar(select(func.count(PullRequest.id)))

    # Total reviews
    review_count = await db.scalar(select(func.count(Review.id)))

    # Findings by severity
    findings_result = await db.execute(
        select(ReviewFinding.severity, func.count(ReviewFinding.id))
        .group_by(ReviewFinding.severity)
    )
    findings_by_severity = {row[0]: row[1] for row in findings_result.fetchall()}

    # Reviews by status
    reviews_result = await db.execute(
        select(Review.status, func.count(Review.id)).group_by(Review.status)
    )
    reviews_by_status = {row[0]: row[1] for row in reviews_result.fetchall()}

    return {
        "total_repositories": repo_count or 0,
        "total_pull_requests": pr_count or 0,
        "total_reviews": review_count or 0,
        "findings_by_severity": findings_by_severity,
        "reviews_by_status": reviews_by_status,
    }
