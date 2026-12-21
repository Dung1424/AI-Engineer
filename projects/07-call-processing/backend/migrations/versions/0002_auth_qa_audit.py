"""Thêm Auth/RBAC 3 vai trò, Review Audit Trail và các cột QA Scorecard & Customer Sentiment."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("email", sa.String(160), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="agent"),
        sa.Column("workspace_id", sa.String(32), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_users_workspace_id", "users", ["workspace_id"])

    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(32),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.String(40), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])

    with op.batch_alter_table("calls") as batch:
        batch.add_column(
            sa.Column("agent_name", sa.String(120), nullable=False, server_default="")
        )

    with op.batch_alter_table("reports") as batch:
        batch.add_column(sa.Column("qa_score", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("final_qa_score", sa.Integer(), nullable=True))
        batch.add_column(
            sa.Column("sentiment_label", sa.String(24), nullable=False, server_default="")
        )
        batch.add_column(sa.Column("sentiment_score", sa.Integer(), nullable=True))
        batch.add_column(
            sa.Column("escalation_risk", sa.String(16), nullable=False, server_default="")
        )

    op.create_table(
        "review_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "call_id",
            sa.String(32),
            sa.ForeignKey("calls.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "report_id",
            sa.String(32),
            sa.ForeignKey("reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor_email", sa.String(160), nullable=False),
        sa.Column("actor_role", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("final_qa_score", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_review_events_call_id", "review_events", ["call_id"])


def downgrade():
    op.drop_index("ix_review_events_call_id", table_name="review_events")
    op.drop_table("review_events")
    with op.batch_alter_table("reports") as batch:
        batch.drop_column("escalation_risk")
        batch.drop_column("sentiment_score")
        batch.drop_column("sentiment_label")
        batch.drop_column("final_qa_score")
        batch.drop_column("qa_score")
    with op.batch_alter_table("calls") as batch:
        batch.drop_column("agent_name")
    op.drop_index("ix_auth_sessions_user_id", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_index("ix_users_workspace_id", table_name="users")
    op.drop_table("users")
