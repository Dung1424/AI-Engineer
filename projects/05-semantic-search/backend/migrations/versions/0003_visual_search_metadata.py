"""Bổ sung metadata thị giác đa tín hiệu (category, dHash, màu sắc, OCR/caption, multi-region) và bảng feedback."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = depends_on = None


def upgrade():
    op.add_column(
        "assets",
        sa.Column("category", sa.String(48), nullable=False, server_default=""),
    )
    op.add_column(
        "assets",
        sa.Column("visual_meta_json", sa.Text, nullable=False, server_default="{}"),
    )
    op.add_column(
        "embeddings",
        sa.Column("region_json", sa.Text, nullable=False, server_default=""),
    )
    op.create_table(
        "visual_feedback",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("owner_id", sa.String(64), nullable=False, index=True),
        sa.Column("query_signature", sa.String(128), nullable=False, index=True),
        sa.Column(
            "asset_id",
            sa.String(32),
            sa.ForeignKey("assets.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("verdict", sa.String(16), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )


def downgrade():
    op.drop_table("visual_feedback")
    op.drop_column("embeddings", "region_json")
    op.drop_column("assets", "visual_meta_json")
    op.drop_column("assets", "category")
