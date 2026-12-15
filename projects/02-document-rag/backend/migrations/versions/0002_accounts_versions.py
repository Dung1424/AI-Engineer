"""Tài khoản và phiên bản; giữ nguyên dữ liệu ẩn danh cũ, không tự gán chủ mới."""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("documents", sa.Column("family_id", sa.String(32), nullable=True))
    op.add_column(
        "documents", sa.Column("version", sa.Integer(), nullable=False, server_default="1")
    )
    op.add_column(
        "documents", sa.Column("is_active", sa.Integer(), nullable=False, server_default="1")
    )
    op.execute("UPDATE documents SET family_id = id")
    op.create_index(
        "uq_active_family",
        "documents",
        ["owner_id", "family_id"],
        unique=True,
        sqlite_where=sa.text("is_active = 1"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "workspace_id",
            sa.String(64),
            sa.ForeignKey("workspaces.id"),
            nullable=False,
            unique=True,
        ),
    )
    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "user_id", sa.String(32), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True
        ),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.String(40), nullable=False),
    )


def downgrade():
    raise RuntimeError("Không tự hạ schema có tài khoản; khôi phục bản sao lưu nếu cần.")
