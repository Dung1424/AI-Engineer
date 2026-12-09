"""Hồ sơ theo phiên, trạng thái hiện hành và ledger chống gửi trùng."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.create_table(
        "profiles",
        sa.Column("owner_id", sa.String(64), primary_key=True),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    op.create_table(
        "item_states",
        sa.Column("owner_id", sa.String(64), sa.ForeignKey("profiles.owner_id"), primary_key=True),
        sa.Column("item_id", sa.String(60), primary_key=True),
        sa.Column("views", sa.Integer(), nullable=False),
        sa.Column("liked", sa.Boolean(), nullable=False),
        sa.Column("hidden", sa.Boolean(), nullable=False),
        sa.CheckConstraint("views >= 0 AND views <= 3"),
    )
    op.create_table(
        "feedback_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("owner_id", sa.String(64), sa.ForeignKey("profiles.owner_id"), nullable=False),
        sa.Column("request_id", sa.String(32), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("applied_revision", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.UniqueConstraint("owner_id", "request_id"),
    )
    op.create_index("ix_feedback_events_owner_id", "feedback_events", ["owner_id"])


def downgrade():
    op.drop_table("feedback_events")
    op.drop_table("item_states")
    op.drop_table("profiles")
