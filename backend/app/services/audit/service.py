"""Audit trail service."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.enums import AuditAction
from app.services.repositories import new_id


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def record(
        self,
        *,
        review_run_id: str,
        actor: str,
        action: AuditAction | str,
        details: dict | None = None,
        actor_id: str | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            id=new_id("audit"),
            review_run_id=review_run_id,
            actor_id=actor_id,
            actor=actor,
            action=(action.value if isinstance(action, AuditAction) else str(action)),
            details=details or {},
        )
        self.db.add(event)
        self.db.flush()
        return event

    def list_events(self, review_run_id: str) -> list[AuditEvent]:
        return list(
            self.db.scalars(
                select(AuditEvent)
                .where(AuditEvent.review_run_id == review_run_id)
                .order_by(AuditEvent.created_at.asc())
            )
        )
