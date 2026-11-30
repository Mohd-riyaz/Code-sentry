"""Records of GitHub review publication attempts."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ReviewPublication(Base, TimestampMixin):
    __tablename__ = "review_publications"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)

    # One attempt per review until a reconciliation workflow is added.
    review_run_id: Mapped[str] = mapped_column(
        ForeignKey("review_runs.id"),
        nullable=False,
        unique=True,
    )

    requested_by_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    head_sha: Mapped[str] = mapped_column(String(64), nullable=False)
    finding_ids: Mapped[list] = mapped_column(JSON, nullable=False)

    # Intended values: sending, published, rejected, outcome-unknown.
    status: Mapped[str] = mapped_column(String(32), nullable=False)

    github_review_id: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )
    github_review_url: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )