"""
app/schemas/review.py — Pydantic schemas for Review API.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TriggerReviewRequest(BaseModel):
    repo_full_name: str = Field(..., example="owner/repo")
    pr_number: int = Field(..., gt=0)


class FindingSchema(BaseModel):
    id: uuid.UUID
    agent_type: str
    severity: str
    title: str
    description: str
    suggestion: str | None = None
    file_path: str | None = None
    line_start: int | None = None
    line_end: int | None = None
    code_snippet: str | None = None
    confidence_score: float = 1.0

    model_config = {"from_attributes": True}


class ReviewResponse(BaseModel):
    id: uuid.UUID
    pull_request_id: uuid.UUID
    status: str
    llm_provider: str
    llm_model: str
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    info_count: int
    summary_report: str | None = None
    findings: list[FindingSchema] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
