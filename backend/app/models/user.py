"""User and per-user preference/session models."""

from __future__ import annotations

from sqlalchemy import JSON, BigInteger, Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    github_login: Mapped[str | None] = mapped_column(String(200), unique=True, nullable=True)
    github_user_id: Mapped[int | None] = mapped_column(
        BigInteger,
        unique=True,
        nullable=True,
    )
    is_demo_user: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class UserPreferences(Base, TimestampMixin):
    __tablename__ = "user_preferences"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    theme: Mapped[str] = mapped_column(String(16), nullable=False, default="dark")
    demo_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_review_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_validation_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class UserSessionState(Base, TimestampMixin):
    __tablename__ = "user_session_state"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    current_review_run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    accepted_patch_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    rejected_patch_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    dismissed_finding_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    demo_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
