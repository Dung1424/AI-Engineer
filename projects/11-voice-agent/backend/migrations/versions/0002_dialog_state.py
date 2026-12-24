"""Thêm cột dialog_state_json vào bảng calls để lưu bộ nhớ hội thoại bền vững qua nhiều lượt."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "calls",
        sa.Column("dialog_state_json", sa.Text(), nullable=False, server_default="{}"),
    )


def downgrade():
    op.drop_column("calls", "dialog_state_json")
