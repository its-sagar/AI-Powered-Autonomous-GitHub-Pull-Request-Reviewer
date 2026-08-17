"""
app/schemas/sync.py — Repository sync schemas.
"""
from __future__ import annotations

from pydantic import BaseModel


class SyncRequest(BaseModel):
    repo_full_name: str


class SyncResponse(BaseModel):
    status: str
    repo_full_name: str
    message: str
