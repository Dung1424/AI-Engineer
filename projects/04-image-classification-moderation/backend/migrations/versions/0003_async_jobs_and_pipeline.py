"""Bổ sung bảng hàng đợi analysis_jobs bền vững (Transactional Outbox + Lease/Retry) và trạng thái xử lý ảnh."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = depends_on = None


def upgrade():
    op.add_column(
        "images",
        sa.Column("processing_state", sa.String(16), nullable=False, server_default="done"),
    )
    op.add_column(
        "images",
        sa.Column("processing_stage", sa.String(32), nullable=False, server_default=""),
    )
    op.add_column(
        "images",
        sa.Column("processing_error", sa.Text, nullable=False, server_default=""),
    )

    op.create_table(
        "analysis_jobs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "image_id",
            sa.String(32),
            sa.ForeignKey("images.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("owner_id", sa.String(64), nullable=False),
        sa.Column("job_type", sa.String(24), nullable=False, server_default="initial"),
        sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
        sa.Column("stage", sa.String(32), nullable=False, server_default=""),
        sa.Column("expected_revision", sa.Integer, nullable=True),
        sa.Column("force_vision", sa.Integer, nullable=False, server_default="0"),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer, nullable=False, server_default="2"),
        sa.Column("lease_until", sa.String(40), nullable=True),
        sa.Column("last_error", sa.Text, nullable=False, server_default=""),
        sa.Column("actor_email", sa.String(254), nullable=True),
        sa.Column("actor_role", sa.String(24), nullable=True),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_analysis_jobs_status_created", "analysis_jobs", ["status", "created_at"])
    op.create_index("ix_analysis_jobs_image_id", "analysis_jobs", ["image_id"])
    op.create_index("ix_analysis_jobs_owner_id", "analysis_jobs", ["owner_id"])


def downgrade():
    op.drop_index("ix_analysis_jobs_owner_id", table_name="analysis_jobs")
    op.drop_index("ix_analysis_jobs_image_id", table_name="analysis_jobs")
    op.drop_index("ix_analysis_jobs_status_created", table_name="analysis_jobs")
    op.drop_table("analysis_jobs")
    op.drop_column("images", "processing_error")
    op.drop_column("images", "processing_stage")
    op.drop_column("images", "processing_state")
