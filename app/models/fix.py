"""
app/models/fix.py — Generated code fix ORM model.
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
    from app.models.test_run import TestRun


class Fix(Base, UUIDMixin, TimestampMixin):
    """An AI-generated code fix (unified diff patch)."""

    __tablename__ = "fixes"

    review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    finding_ids: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    diff_patch: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    fix_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fix_pr_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    fix_pr_number: Mapped[int | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default="generated"
    )  # generated | testing | passed | failed | applied | rejected
    llm_provider: Mapped[str] = mapped_column(default="gemini")

    # Relationships
    review: Mapped["Review"] = relationship("Review", back_populates="fixes")
    test_runs: Mapped[list["TestRun"]] = relationship(
        "TestRun", back_populates="fix", cascade="all, delete-orphan"
    )
