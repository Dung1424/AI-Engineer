"""Bổ sung cột tags_json trên bảng assets để hỗ trợ gắn thẻ và lọc tìm kiếm."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = depends_on = None


def upgrade():
    op.add_column(
        "assets",
        sa.Column("tags_json", sa.Text, nullable=False, server_default="[]"),
    )


def downgrade():
    op.drop_column("assets", "tags_json")
