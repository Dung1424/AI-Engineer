"""Mở rộng hóa đơn/hợp đồng IDP và trường kiểm toán review_events; giữ dữ liệu cũ."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = depends_on = None


def upgrade():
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
    pass
