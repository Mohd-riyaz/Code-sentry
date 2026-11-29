"""Review run, file snapshots, findings, and AI invocation models."""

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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.repository import PullRequest


class ReviewRun(Base, TimestampMixin):
    __tablename__ = "review_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    repository_id: Mapped[str] = mapped_column(ForeignKey("repositories.id"), nullable=False, index=True)
    pull_request_id: Mapped[str] = mapped_column(ForeignKey("pull_requests.id"), nullable=False, index=True)
    pr_number: Mapped[int] = mapped_column(Integer, nullable=False)
    # Exact revision under review — recorded at creation and never mutated.
    base_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    head_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued", index=True)
    analysis_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    analysis_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stage: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Display label (user email) for the frontend `triggeredBy` field.
    triggered_by: Mapped[str] = mapped_column(String(320), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    findings_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    patches_accepted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    patches_rejected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    pull_request: Mapped[PullRequest] = relationship()
    files: Mapped[list[FileSnapshot]] = relationship(
        back_populates="review_run", cascade="all, delete-orphan"
    )
    findings: Mapped[list[Finding]] = relationship(back_populates="review_run", cascade="all, delete-orphan")


class FileSnapshot(Base, TimestampMixin):
    """Snapshot of a changed file at the reviewed head revision.

    Evidence record: what was reviewed, plus the content used for analysis and
    patch applicability checks.
    """

    __tablename__ = "file_snapshots"
    __table_args__ = (UniqueConstraint("review_run_id", "path", name="uq_file_snapshots_run_path"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    review_run_id: Mapped[str] = mapped_column(ForeignKey("review_runs.id"), nullable=False, index=True)
    path: Mapped[str] = mapped_column(String(1000), nullable=False)
    change_type: Mapped[str] = mapped_column(String(16), nullable=False, default="modified")
    additions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deletions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    diff: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str | None] = mapped_column(String(32), nullable=True)
    blob_sha: Mapped[str | None] = mapped_column(String(80), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_truncated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    review_run: Mapped[ReviewRun] = relationship(back_populates="files")


class Finding(Base, TimestampMixin):
    __tablename__ = "findings"
    __table_args__ = (UniqueConstraint("review_run_id", "dedupe_key", name="uq_findings_run_dedupe"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    review_run_id: Mapped[str] = mapped_column(ForeignKey("review_runs.id"), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_tool: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    line_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    column_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    code_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggestion: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open", index=True)
    # Evidence
    rule_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rule_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    references: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    # Source context lines (bounded)
    context_before: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    context_after: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    highlighted_line: Mapped[str | None] = mapped_column(Text, nullable=True)
    # AI-generated content (labeled, never presented as confirmed fact)
    ai_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_explanation_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(300), nullable=False)

    review_run: Mapped[ReviewRun] = relationship(back_populates="findings")


class AiInvocation(Base, TimestampMixin):
    """Evidence record of a call to an LLM provider."""

    __tablename__ = "ai_invocations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    review_run_id: Mapped[str | None] = mapped_column(ForeignKey("review_runs.id"), nullable=True, index=True)
    finding_id: Mapped[str | None] = mapped_column(ForeignKey("findings.id"), nullable=True, index=True)
    patch_id: Mapped[str | None] = mapped_column(ForeignKey("patches.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)  # explanation | patch
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # succeeded | failed | timeout
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    context_chars: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
