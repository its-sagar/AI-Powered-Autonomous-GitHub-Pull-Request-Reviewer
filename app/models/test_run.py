"""
app/models/test_run.py — Docker sandbox test execution results.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.fix import Fix


class TestRun(Base, UUIDMixin, TimestampMixin):
    """A sandboxed test execution for a generated fix."""

    __tablename__ = "test_runs"

    fix_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fixes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    container_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default="pending"
    )  # pending | running | passed | failed | error
    static_analysis_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    security_scan_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    unit_test_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    integration_test_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    build_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    dependency_scan_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    exit_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stdout: Mapped[str | None] = mapped_column(Text, nullable=True)
    stderr: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Relationships
    fix: Mapped["Fix"] = relationship("Fix", back_populates="test_runs")
