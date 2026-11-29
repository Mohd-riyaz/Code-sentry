"""Patch, check definition, validation run, and check run models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.review import Finding


class Patch(Base, TimestampMixin):
    __tablename__ = "patches"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    finding_id: Mapped[str] = mapped_column(ForeignKey("findings.id"), nullable=False, index=True)
    review_run_id: Mapped[str] = mapped_column(ForeignKey("review_runs.id"), nullable=False, index=True)
    # Source revision this patch was generated against (never mutated).
    base_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    head_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unified_diff: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", index=True)
    decided_by: Mapped[str | None] = mapped_column(String(320), nullable=True)
    decided_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    generator: Mapped[str] = mapped_column(String(64), nullable=False, default="ai")
    ai_invocation_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    instruction: Mapped[str | None] = mapped_column(Text, nullable=True)
    files: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    additions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deletions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    applicable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    applicability_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    finding: Mapped[Finding] = relationship()


class CheckDefinition(Base, TimestampMixin):
    """Configured validation check (the frontend `Check` type)."""

    __tablename__ = "check_definitions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="custom")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    command: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=120)
    config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class ValidationRun(Base, TimestampMixin):
    __tablename__ = "validation_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    patch_id: Mapped[str] = mapped_column(ForeignKey("patches.id"), nullable=False, index=True)
    review_run_id: Mapped[str] = mapped_column(ForeignKey("review_runs.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending", index=True)
    overall_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    runner: Mapped[str] = mapped_column(String(32), nullable=False, default="simulated")
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Verified only when every required check actually passed.
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    required_checks_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    required_checks_passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    check_runs: Mapped[list[CheckRun]] = relationship(
        back_populates="validation_run", cascade="all, delete-orphan"
    )


class CheckRun(Base, TimestampMixin):
    __tablename__ = "check_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    validation_run_id: Mapped[str] = mapped_column(
        ForeignKey("validation_runs.id"), nullable=False, index=True
    )
    patch_id: Mapped[str] = mapped_column(ForeignKey("patches.id"), nullable=False, index=True)
    check_id: Mapped[str] = mapped_column(String(64), nullable=False)
    check_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    exit_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output: Mapped[str | None] = mapped_column(Text, nullable=True)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    validation_run: Mapped[ValidationRun] = relationship(back_populates="check_runs")


class PatchQualityScore(Base, TimestampMixin):
    """Optional heuristic quality score for a patch (evidence, not a verdict)."""

    __tablename__ = "patch_quality_scores"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    patch_id: Mapped[str] = mapped_column(ForeignKey("patches.id"), nullable=False, index=True)
    score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)


__all__ = ["Patch", "CheckDefinition", "ValidationRun", "CheckRun", "PatchQualityScore"]
