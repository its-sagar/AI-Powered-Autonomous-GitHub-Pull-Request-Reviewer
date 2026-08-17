"""
app/services/approval_service.py — HITL approval checkpoint service.

Manages the 4 approval checkpoints and triggers the next pipeline stage
when approved.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.approval import Approval
from app.models.review import Review
from app.schemas.approval import ApprovalRequest, ApprovalResponse
from app.utils.logging import get_logger
from app.websocket.manager import ws_manager

logger = get_logger(__name__)

CHECKPOINT_NEXT_ACTION = {
    "approval_1_generate_fix": "generate_fix",
    "approval_2_run_tests": "run_tests",
    "approval_3_create_pr": "create_pr",
    "approval_4_final": "complete",
}


class ApprovalService:
    """Manages HITL approval checkpoints."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def process_approval(self, request: ApprovalRequest) -> ApprovalResponse:
        """
        Record an approval decision and trigger the next pipeline step.

        The AI NEVER takes action without explicit approval.
        """
        review = await self._db.scalar(
            select(Review).where(Review.id == request.review_id)
        )
        if not review:
            raise ValueError(f"Review {request.review_id} not found")

        # Record the approval
        approval = Approval(
            review_id=request.review_id,
            checkpoint=request.checkpoint,
            decision=request.decision,
            approved_by=request.approved_by or "system",
            comment=request.comment,
        )
        self._db.add(approval)
        await self._db.flush()

        next_action = None

        if request.decision == "approved":
            next_action = CHECKPOINT_NEXT_ACTION.get(request.checkpoint)
            logger.info(
                "Approval granted",
                checkpoint=request.checkpoint,
                next_action=next_action,
                review_id=str(request.review_id),
            )

            # Broadcast approval event
            await ws_manager.send_event(
                str(request.review_id),
                "approval_received",
                f"Approval received for {request.checkpoint}. Proceeding with {next_action}.",
                data={"checkpoint": request.checkpoint, "next_action": next_action},
            )

            # Trigger next stage via Celery
            await self._trigger_next_stage(request.checkpoint, str(request.review_id))

        else:
            logger.info(
                "Approval rejected",
                checkpoint=request.checkpoint,
                review_id=str(request.review_id),
            )
            await ws_manager.send_event(
                str(request.review_id),
                "waiting_for_approval",
                f"Action rejected at {request.checkpoint}. Pipeline stopped.",
            )

        await self._db.commit()
        await self._db.refresh(approval)

        return ApprovalResponse(
            id=approval.id,
            review_id=approval.review_id,
            checkpoint=approval.checkpoint,
            decision=approval.decision,
            approved_by=approval.approved_by,
            comment=approval.comment,
            next_action=next_action,
            created_at=approval.created_at,
        )

    async def _trigger_next_stage(self, checkpoint: str, review_id: str) -> None:
        """Trigger the next Celery task based on the approved checkpoint."""
        from app.workers import tasks as celery_tasks

        if checkpoint == "approval_1_generate_fix":
            celery_tasks.run_fix_generation.delay(review_id=review_id)

        elif checkpoint == "approval_2_run_tests":
            celery_tasks.run_tests.delay(review_id=review_id)

        elif checkpoint == "approval_3_create_pr":
            celery_tasks.run_create_pr.delay(review_id=review_id)
