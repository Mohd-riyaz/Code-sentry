"""Add GitHub review publication records.

Revision ID: b82f410a2c35
Revises: a74bf56d0e21
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "b82f410a2c35"
down_revision = "a74bf56d0e21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "review_publications",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("review_run_id", sa.String(length=64), nullable=False),
        sa.Column(
            "requested_by_user_id",
            sa.String(length=64),
            nullable=False,
        ),
        sa.Column("head_sha", sa.String(length=64), nullable=False),
        sa.Column("finding_ids", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("github_review_id", sa.BigInteger(), nullable=True),
        sa.Column("github_review_url", sa.String(length=1000), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["review_run_id"],
            ["review_runs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_user_id"],
            ["users.id"],
        ),
        sa.UniqueConstraint(
            "review_run_id",
            name="uq_review_publications_review_run_id",
        ),
    )


def downgrade() -> None:
    op.drop_table("review_publications")