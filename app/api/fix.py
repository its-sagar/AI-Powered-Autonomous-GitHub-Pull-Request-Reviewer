"""
app/api/fix.py — Fix generation, testing, and PR creation endpoints.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.fix import (
    CreatePRRequest,
    CreatePRResponse,
    GenerateFixRequest,
    GenerateFixResponse,
    RunTestsRequest,
    RunTestsResponse,
)
from app.services.fix_service import FixService
from app.utils.logging import get_logger

router = APIRouter(prefix="", tags=["Fix"])
logger = get_logger(__name__)


@router.post("/generate-fix", response_model=GenerateFixResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_fix(
    request: GenerateFixRequest,
    db: AsyncSession = Depends(get_db),
) -> GenerateFixResponse:
    """Generate minimal code fix patches for findings in a review."""
    service = FixService(db)
    return await service.generate_fix(request.review_id)


@router.post("/run-tests", response_model=RunTestsResponse, status_code=status.HTTP_202_ACCEPTED)
async def run_tests(
    request: RunTestsRequest,
    db: AsyncSession = Depends(get_db),
) -> RunTestsResponse:
    """Run tests for a generated fix in an isolated Docker sandbox."""
    service = FixService(db)
    return await service.run_tests(request.fix_id)


@router.post("/create-pr", response_model=CreatePRResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_pr(
    request: CreatePRRequest,
    db: AsyncSession = Depends(get_db),
) -> CreatePRResponse:
    """Create a fix Pull Request on GitHub after test approval."""
    service = FixService(db)
    return await service.create_fix_pr(request.fix_id)
