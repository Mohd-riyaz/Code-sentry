"""Add stable GitHub user ID.

Revision ID: a74bf56d0e21
Revises: 23da2e05dc92
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "a74bf56d0e21"
down_revision = "23da2e05dc92"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("github_user_id", sa.BigInteger(), nullable=True)
        )
        batch_op.create_unique_constraint(
            "uq_users_github_user_id",
            ["github_user_id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint(
            "uq_users_github_user_id",
            type_="unique",
        )
        batch_op.drop_column("github_user_id")