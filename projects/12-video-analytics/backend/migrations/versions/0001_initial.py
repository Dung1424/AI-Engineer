"""Khởi tạo 5 bảng Mây Vision (videos, zone_rules, analysis_jobs, events, track_summaries).

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "videos",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("scenario_type", sa.String(40), nullable=False, server_default="custom"),
        sa.Column("source_path", sa.Text(), nullable=False),
        sa.Column("poster_path", sa.Text(), nullable=False, server_default=""),
        sa.Column("width", sa.Integer(), nullable=False, server_default="960"),
        sa.Column("height", sa.Integer(), nullable=False, server_default="540"),
        sa.Column("fps", sa.Float(), nullable=False, server_default="15.0"),
        sa.Column("duration_sec", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("frame_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_sample", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.String(40), nullable=False),
    )

    op.create_table(
        "zone_rules",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "video_id",
            sa.String(32),
            sa.ForeignKey("videos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("rule_type", sa.String(32), nullable=False),
        sa.Column("points_json", sa.Text(), nullable=False),
        sa.Column("target_classes_json", sa.Text(), nullable=False),
        sa.Column("min_dwell_sec", sa.Float(), nullable=False, server_default="1.5"),
        sa.Column("cooldown_sec", sa.Float(), nullable=False, server_default="4.0"),
        sa.Column("color", sa.String(24), nullable=False, server_default="#ef4444"),
        sa.Column("enabled", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_zone_rules_video_id", "zone_rules", ["video_id"])

    op.create_table(
        "analysis_jobs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "video_id",
            sa.String(32),
            sa.ForeignKey("videos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(24), nullable=False, server_default="queued"),
        sa.Column("engine", sa.String(40), nullable=False, server_default="yolo_bytetrack"),
        sa.Column("target_fps", sa.Float(), nullable=False, server_default="6.0"),
        sa.Column("confidence_threshold", sa.Float(), nullable=False, server_default="0.35"),
        sa.Column("progress_pct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("frames_processed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_frames_sampled", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("annotated_video_path", sa.Text(), nullable=False, server_default=""),
        sa.Column("metrics_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("timeline_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("summary_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("summary_source", sa.String(32), nullable=False, server_default="deterministic"),
        sa.Column("error_message", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("completed_at", sa.String(40), nullable=False, server_default=""),
    )
    op.create_index("ix_analysis_jobs_video_id", "analysis_jobs", ["video_id"])

    op.create_table(
        "events",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "job_id",
            sa.String(32),
            sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("video_id", sa.String(32), nullable=False),
        sa.Column("rule_id", sa.String(32), nullable=False),
        sa.Column("rule_name", sa.String(120), nullable=False),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False, server_default="info"),
        sa.Column("track_id", sa.Integer(), nullable=False),
        sa.Column("object_class", sa.String(40), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("timestamp_sec", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("frame_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("dwell_sec", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("snapshot_path", sa.Text(), nullable=False, server_default=""),
        sa.Column("detail_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_events_job_id", "events", ["job_id"])
    op.create_index("ix_events_video_id", "events", ["video_id"])

    op.create_table(
        "track_summaries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "job_id",
            sa.String(32),
            sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("track_id", sa.Integer(), nullable=False),
        sa.Column("object_class", sa.String(40), nullable=False),
        sa.Column("first_seen_sec", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("last_seen_sec", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("max_dwell_sec", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("frames_seen", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("peak_confidence", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("crossed_directions_json", sa.Text(), nullable=False, server_default="[]"),
    )
    op.create_index("ix_track_summaries_job_id", "track_summaries", ["job_id"])


def downgrade() -> None:
    op.drop_table("track_summaries")
    op.drop_table("events")
    op.drop_table("analysis_jobs")
    op.drop_table("zone_rules")
    op.drop_table("videos")
