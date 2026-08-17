"""
app/api/review.py — Review management endpoints.

GET  /review/{id}  — Fetch a review with all findings
POST /review       — Manually trigger a review for a PR
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.review_service import ReviewService
from app.schemas.review import ReviewResponse, TriggerReviewRequest
from app.utils.logging import get_logger

router = APIRouter(prefix="/review", tags=["Review"])
logger = get_logger(__name__)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def trigger_review(
    request: TriggerReviewRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Manually trigger a review for a given repository + PR number."""
    service = ReviewService(db)
    review_id = await service.trigger_review(
        repo_full_name=request.repo_full_name,
        pr_number=request.pr_number,
    )
    return {"status": "accepted", "review_id": str(review_id)}


@router.get("/{review_id}", response_model=ReviewResponse)
async def get_review(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> ReviewResponse:
    """Get a review with all its findings."""
    service = ReviewService(db)
    review = await service.get_review(review_id)
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return review
