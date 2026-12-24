"""Bổ sung cột hiệu chuẩn đo tốc độ Homography (zone_rules, events, track_summaries).

Revision ID: 0002_speed_analytics
Revises: 0001_initial
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_speed_analytics"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "zone_rules",
        sa.Column("real_width_m", sa.Float(), nullable=False, server_default="12.0"),
    )
    op.add_column(
        "zone_rules",
        sa.Column("real_length_m", sa.Float(), nullable=False, server_default="25.0"),
    )
    op.add_column(
        "zone_rules",
        sa.Column("speed_limit_kmh", sa.Float(), nullable=False, server_default="60.0"),
    )
    op.add_column(
        "events",
        sa.Column("speed_kmh", sa.Float(), nullable=False, server_default="0.0"),
    )
    op.add_column(
        "track_summaries",
        sa.Column("avg_speed_kmh", sa.Float(), nullable=False, server_default="0.0"),
    )
    op.add_column(
        "track_summaries",
        sa.Column("peak_speed_kmh", sa.Float(), nullable=False, server_default="0.0"),
    )


def downgrade() -> None:
    op.drop_column("track_summaries", "peak_speed_kmh")
    op.drop_column("track_summaries", "avg_speed_kmh")
    op.drop_column("events", "speed_kmh")
    op.drop_column("zone_rules", "speed_limit_kmh")
    op.drop_column("zone_rules", "real_length_m")
    op.drop_column("zone_rules", "real_width_m")
