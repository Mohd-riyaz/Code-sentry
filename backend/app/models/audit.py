"""Audit events and GitHub write approval records."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class AuditEvent(Base, TimestampMixin):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    review_run_id: Mapped[str] = mapped_column(ForeignKey("review_runs.id"), nullable=False, index=True)
    actor_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    actor: Mapped[str] = mapped_column(String(200), nullable=False, default="system")
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class ApprovalEvent(Base, TimestampMixin):
    """A GitHub write approval record.

    This stage performs NO GitHub writes: execution endpoints always refuse.
    The record exists so the approval trail (actor, repository, target branch,
    patch, revision, action) is captured and auditable.
    """

    __tablename__ = "approval_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    patch_id: Mapped[str] = mapped_column(ForeignKey("patches.id"), nullable=False, index=True)
    review_run_id: Mapped[str] = mapped_column(ForeignKey("review_runs.id"), nullable=False, index=True)
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id"), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    target_repository: Mapped[str] = mapped_column(String(400), nullable=False)
    target_branch: Mapped[str] = mapped_column(String(200), nullable=False)
    commit_message: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    base_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    head_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending_approval", index=True)
    requested_by: Mapped[str] = mapped_column(String(320), nullable=False)
    requested_by_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(320), nullable=True)
    approved_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
