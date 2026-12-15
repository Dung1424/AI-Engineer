"""Tài khoản, RBAC, phiên CSRF và mở rộng hóa đơn/hợp đồng IDP; giữ dữ liệu cũ."""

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
        sa.Column("role", sa.String(20), nullable=False, server_default="admin"),
        sa.Column("workspace_id", sa.String(64), nullable=False),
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
            nullable=True,
        ),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.String(40), nullable=False),
    )
    op.add_column(
        "documents",
        sa.Column("line_items_json", sa.Text, nullable=False, server_default="[]"),
    )
    op.add_column("documents", sa.Column("classified_kind", sa.String(20), nullable=True))
    op.add_column("documents", sa.Column("classification_confidence", sa.String(16), nullable=True))
    op.add_column("documents", sa.Column("rejection_reason", sa.Text, nullable=True))
    op.add_column("documents", sa.Column("approved_by", sa.String(254), nullable=True))
    op.add_column("documents", sa.Column("approved_at", sa.String(40), nullable=True))
    op.add_column(
        "documents",
        sa.Column("extraction_meta_json", sa.Text, nullable=False, server_default="{}"),
    )
    op.add_column("review_events", sa.Column("actor_email", sa.String(254), nullable=True))
    op.add_column("review_events", sa.Column("actor_role", sa.String(20), nullable=True))
    op.add_column("review_events", sa.Column("note", sa.Text, nullable=True))


def downgrade():
    op.drop_table("auth_sessions")
    op.drop_table("users")
