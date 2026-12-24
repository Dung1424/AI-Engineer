"""Bổ sung cột analytics_profile (traffic | people | mixed) vào bảng videos và tự phân loại dữ liệu sẵn có.

Revision ID: 0003_video_profile
Revises: 0002_speed_analytics
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_video_profile"
down_revision = "0002_speed_analytics"
branch_labels = None
depends_on = None


def _classify_profile(vid_id: str, scenario_type: str, title: str, source_path: str) -> str:
    low = f"{vid_id} {scenario_type} {title} {source_path}".lower()
    if vid_id == "VID-PARKING-02" or scenario_type == "parking":
        return "mixed"
    if any(
        kw in low
        for kw in ("cao tốc", "cao toc", "vehicles", "highway", "ô tô", "xe tải", "làn xe")
    ):
        return "traffic"
    if any(
        kw in low
        for kw in (
            "retail",
            "warehouse",
            "người",
            "nguoi",
            "people",
            "market",
            "subway",
            "sân ga",
            "siêu thị",
            "grocery",
            "công nhân",
            "worker",
            "văn phòng",
            "phố đi bộ",
            "quảng trường",
            "dừng chân",
        )
    ):
        return "people"
    return "mixed"


def upgrade() -> None:
    op.add_column(
        "videos",
        sa.Column(
            "analytics_profile",
            sa.String(24),
            nullable=False,
            server_default="mixed",
        ),
    )
    conn = op.get_bind()
    rows = conn.execute(
        sa.text("SELECT id, scenario_type, title, source_path FROM videos")
    ).fetchall()
    for row in rows:
        profile = _classify_profile(
            str(row[0] or ""), str(row[1] or ""), str(row[2] or ""), str(row[3] or "")
        )
        conn.execute(
            sa.text("UPDATE videos SET analytics_profile = :p WHERE id = :id"),
            {"p": profile, "id": row[0]},
        )


def downgrade() -> None:
    op.drop_column("videos", "analytics_profile")
