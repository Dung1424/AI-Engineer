"""Phiên bản tài liệu; giữ nguyên dữ liệu cũ trong kho local."""

import sqlalchemy as sa
from alembic import op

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


def downgrade():
    raise RuntimeError("Không tự hạ schema phiên bản tài liệu; khôi phục bản sao lưu nếu cần.")
