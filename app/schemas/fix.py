"""
app/schemas/fix.py — Pydantic schemas for fix generation and testing.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class GenerateFixRequest(BaseModel):
    review_id: uuid.UUID


class GenerateFixResponse(BaseModel):
    fix_id: uuid.UUID
    status: str
    message: str


class RunTestsRequest(BaseModel):
    fix_id: uuid.UUID


class RunTestsResponse(BaseModel):
    test_run_id: uuid.UUID
    status: str
    message: str


class CreatePRRequest(BaseModel):
    fix_id: uuid.UUID


class CreatePRResponse(BaseModel):
    pr_url: str
    pr_number: int
    branch: str
    status: str
