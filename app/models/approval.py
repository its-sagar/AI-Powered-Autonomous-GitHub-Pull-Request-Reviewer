"""
app/models/approval.py — HITL approval checkpoints.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.review import Review


class Approval(Base, UUIDMixin, TimestampMixin):
    """Human approval checkpoint in the HITL workflow."""

    __tablename__ = "approvals"

    review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    checkpoint: Mapped[str] = mapped_column(String(50), nullable=False)
    # approval_1_generate_fix | approval_2_run_tests | approval_3_create_pr | approval_4_final
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    # approved | rejected | pending
    approved_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    review: Mapped["Review"] = relationship("Review", back_populates="approvals")
