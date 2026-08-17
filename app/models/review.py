"""
app/models/review.py — Review ORM model.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.pull_request import PullRequest
    from app.models.review_finding import ReviewFinding
    from app.models.fix import Fix
    from app.models.approval import Approval


class Review(Base, UUIDMixin, TimestampMixin):
    """An AI review of a Pull Request."""

    __tablename__ = "reviews"

    pull_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("pull_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        default="pending"
    )  # pending | running | completed | failed
    llm_provider: Mapped[str] = mapped_column(default="gemini")
    llm_model: Mapped[str] = mapped_column(default="gemini-2.5-flash")
    total_findings: Mapped[int] = mapped_column(Integer, default=0)
    critical_count: Mapped[int] = mapped_column(Integer, default=0)
    high_count: Mapped[int] = mapped_column(Integer, default=0)
    medium_count: Mapped[int] = mapped_column(Integer, default=0)
    low_count: Mapped[int] = mapped_column(Integer, default=0)
    info_count: Mapped[int] = mapped_column(Integer, default=0)
    summary_report: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_plan: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    github_review_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    pull_request: Mapped["PullRequest"] = relationship("PullRequest", back_populates="reviews")
    findings: Mapped[list["ReviewFinding"]] = relationship(
        "ReviewFinding", back_populates="review", cascade="all, delete-orphan"
    )
    fixes: Mapped[list["Fix"]] = relationship(
        "Fix", back_populates="review", cascade="all, delete-orphan"
    )
    approvals: Mapped[list["Approval"]] = relationship(
        "Approval", back_populates="review", cascade="all, delete-orphan"
    )
