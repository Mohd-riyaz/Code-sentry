"""User preferences and session state."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.user import User, UserPreferences, UserSessionState


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def ensure_preferences(self, user: User) -> UserPreferences:
        prefs = self.db.get(UserPreferences, user.id)
        if prefs is None:
            prefs = UserPreferences(user_id=user.id)
            self.db.add(prefs)
            self.db.flush()
        return prefs

    def ensure_session(self, user: User) -> UserSessionState:
        state = self.db.get(UserSessionState, user.id)
        if state is None:
            state = UserSessionState(user_id=user.id)
            self.db.add(state)
            self.db.flush()
        return state
