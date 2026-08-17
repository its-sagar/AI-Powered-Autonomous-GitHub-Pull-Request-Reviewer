"""
app/schemas/approval.py — Pydantic schemas for HITL approval workflow.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ApprovalRequest(BaseModel):
    review_id: uuid.UUID
    checkpoint: Literal[
        "approval_1_generate_fix",
        "approval_2_run_tests",
        "approval_3_create_pr",
        "approval_4_final",
    ]
    decision: Literal["approved", "rejected"]
    approved_by: str | None = None
    comment: str | None = None


class ApprovalResponse(BaseModel):
    id: uuid.UUID
    review_id: uuid.UUID
    checkpoint: str
    decision: str
    approved_by: str | None
    comment: str | None
    next_action: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
