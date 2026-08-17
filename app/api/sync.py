"""
app/api/sync.py — Repository sync endpoint.

POST /sync — trigger a manual repository sync + incremental re-embedding.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.sync import SyncRequest, SyncResponse
from app.services.repository_service import RepositoryService

router = APIRouter(prefix="/sync", tags=["Sync"])


@router.post("", response_model=SyncResponse, status_code=status.HTTP_202_ACCEPTED)
async def sync_repository(
    request: SyncRequest,
    db: AsyncSession = Depends(get_db),
) -> SyncResponse:
    """Trigger a manual sync for a repository and update vector embeddings."""
    service = RepositoryService(db)
    return await service.sync(request.repo_full_name)
