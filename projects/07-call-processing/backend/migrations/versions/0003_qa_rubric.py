"""Thêm bảng qa_rubrics lưu bộ tiêu chí chấm điểm QA động và luật điểm liệt."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "qa_rubrics",
        sa.Column("owner_id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("criteria_json", sa.Text(), nullable=False),
        sa.Column("fatal_rules_json", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
    )


def downgrade():
    op.drop_table("qa_rubrics")
