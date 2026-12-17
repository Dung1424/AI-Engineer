"""Bổ sung tài khoản RBAC, phiên CSRF, policy động theo kho, perceptual hash và mức ưu tiên."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("password_hash", sa.Text, nullable=False),
        sa.Column("role", sa.String(24), nullable=False, server_default="admin"),
        sa.Column("workspace_id", sa.String(64), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_workspace_id", "users", ["workspace_id"])

    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(32),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])

    op.create_table(
        "workspace_policies",
        sa.Column("workspace_id", sa.String(64), primary_key=True),
        sa.Column("policy_json", sa.Text, nullable=False),
        sa.Column("updated_by", sa.String(254), nullable=True),
        sa.Column("updated_at", sa.String(40), nullable=False),
    )

    op.add_column(
        "images",
        sa.Column("perceptual_hash", sa.String(32), nullable=False, server_default=""),
    )
    op.create_index("ix_images_perceptual_hash", "images", ["perceptual_hash"])
    op.add_column(
        "images",
        sa.Column("risk_score", sa.Integer, nullable=False, server_default="0"),
    )
    op.add_column(
        "images",
        sa.Column("priority", sa.String(16), nullable=False, server_default="normal"),
    )
    op.add_column("images", sa.Column("reviewed_by", sa.String(254), nullable=True))
    op.add_column("images", sa.Column("reviewed_at", sa.String(40), nullable=True))

    op.add_column("review_events", sa.Column("actor_email", sa.String(254), nullable=True))
    op.add_column("review_events", sa.Column("actor_role", sa.String(24), nullable=True))


def downgrade():
    op.drop_column("review_events", "actor_role")
    op.drop_column("review_events", "actor_email")
    op.drop_column("images", "reviewed_at")
    op.drop_column("images", "reviewed_by")
    op.drop_column("images", "priority")
    op.drop_column("images", "risk_score")
    op.drop_index("ix_images_perceptual_hash", table_name="images")
    op.drop_column("images", "perceptual_hash")
    op.drop_table("workspace_policies")
    op.drop_index("ix_auth_sessions_expires_at", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_index("ix_users_workspace_id", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
