"""
app/api/approval.py — HITL approval workflow endpoint.

POST /approval — submit an approval decision for a checkpoint.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.approval import ApprovalRequest, ApprovalResponse
from app.services.approval_service import ApprovalService
from app.utils.logging import get_logger

router = APIRouter(prefix="/approval", tags=["Approval"])
logger = get_logger(__name__)


@router.post("", response_model=ApprovalResponse, status_code=status.HTTP_200_OK)
async def submit_approval(
    request: ApprovalRequest,
    db: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    """
    Submit an approval or rejection decision for a HITL checkpoint.

    Checkpoints:
    - approval_1_generate_fix   → Should AI generate fixes?
    - approval_2_run_tests      → Should AI run tests?
    - approval_3_create_pr      → Should AI create a fix PR?
    - approval_4_final          → (Informational: developer merges manually)
    """
    service = ApprovalService(db)
    result = await service.process_approval(request)
    return result
