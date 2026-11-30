"""Tests for the stable GitHub user ID column."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.models  # noqa: F401 - register models with SQLAlchemy metadata
from app.db.base import Base
from app.models.user import User


def test_github_user_id_is_unique_and_supports_large_values():
    engine = create_engine("sqlite://")

    try:
        Base.metadata.create_all(engine)

        with Session(engine) as db:
            db.add(
                User(
                    id="user-1",
                    email="first@example.invalid",
                    display_name="First",
                    github_user_id=4_294_967_296,
                )
            )
            db.commit()

            db.add(
                User(
                    id="user-2",
                    email="second@example.invalid",
                    display_name="Second",
                    github_user_id=4_294_967_296,
                )
            )

            with pytest.raises(IntegrityError):
                db.commit()

            db.rollback()
    finally:
        engine.dispose()


def test_existing_users_can_have_no_github_user_id():
    engine = create_engine("sqlite://")

    try:
        Base.metadata.create_all(engine)

        with Session(engine) as db:
            db.add_all(
                [
                    User(
                        id="user-1",
                        email="first@example.invalid",
                        display_name="First",
                        github_user_id=None,
                    ),
                    User(
                        id="user-2",
                        email="second@example.invalid",
                        display_name="Second",
                        github_user_id=None,
                    ),
                ]
            )
            db.commit()
    finally:
        engine.dispose()