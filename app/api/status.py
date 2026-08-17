"""
app/api/status.py — Pipeline status endpoint.

GET /status/{review_id} — get the current pipeline status for a review.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.review_service import ReviewService

router = APIRouter(prefix="/status", tags=["Status"])


@router.get("/{review_id}")
async def get_status(
    review_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get current pipeline status and event log for a review."""
    service = ReviewService(db)
    result = await service.get_status(review_id)
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return result
