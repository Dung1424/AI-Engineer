"""Lưu kế hoạch/metadata lượt và khóa phiên bot, giữ nguyên lịch sử trước M4."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "conversations", sa.Column("bot_epoch", sa.Integer(), nullable=False, server_default="0")
    )
    for name in ["reply_plan_json", "trace_json", "action_json"]:
        op.add_column("turns", sa.Column(name, sa.Text(), nullable=False, server_default="{}"))


def downgrade():
    raise RuntimeError("Không hạ migration có lịch sử nguồn; phục hồi bản backup đã kiểm.")
