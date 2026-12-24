"""Bổ sung cột face_meta_json vào track_summaries cho thống kê Tuổi / Giới tính / Cảm xúc.

Revision ID: 0004_face_meta
Revises: 0003_video_profile
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = "0004_face_meta"
down_revision = "0003_video_profile"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "track_summaries",
        sa.Column("face_meta_json", sa.Text(), nullable=False, server_default="{}"),
    )


def downgrade() -> None:
    op.drop_column("track_summaries", "face_meta_json")
