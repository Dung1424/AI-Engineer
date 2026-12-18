"""Thêm bảng Auth/RBAC, Onboarding, Policy động, Exposure Telemetry và Catalog CRUD."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("email", sa.String(160), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="member"),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_table(
        "auth_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(32),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.String(40), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])

    with op.batch_alter_table("profiles") as batch:
        batch.add_column(
            sa.Column(
                "preferred_categories_json",
                sa.Text(),
                nullable=False,
                server_default="[]",
            )
        )

    with op.batch_alter_table("item_states") as batch:
        batch.add_column(sa.Column("updated_at", sa.String(40), nullable=False, server_default=""))

    op.create_table(
        "custom_catalog_items",
        sa.Column("id", sa.String(60), primary_key=True),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("category", sa.String(30), nullable=False),
        sa.Column("category_label", sa.String(60), nullable=False),
        sa.Column("tags_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("level", sa.String(40), nullable=False, server_default="Cơ bản"),
        sa.Column("created_by", sa.String(160), nullable=False, server_default=""),
        sa.Column("created_at", sa.String(40), nullable=False),
    )

    op.create_table(
        "recommendation_policies",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("content_weight", sa.Float(), nullable=False, server_default="0.60"),
        sa.Column("collaborative_weight", sa.Float(), nullable=False, server_default="0.30"),
        sa.Column("popular_weight", sa.Float(), nullable=False, server_default="0.10"),
        sa.Column("diversity_lambda", sa.Float(), nullable=False, server_default="0.78"),
        sa.Column("negative_penalty", sa.Float(), nullable=False, server_default="0.35"),
        sa.Column("cold_item_boost", sa.Float(), nullable=False, server_default="0.08"),
        sa.Column("recency_half_life_days", sa.Float(), nullable=False, server_default="14.0"),
        sa.Column("updated_at", sa.String(40), nullable=False, server_default=""),
        sa.Column("updated_by", sa.String(160), nullable=False, server_default=""),
    )

    op.create_table(
        "recommendation_impressions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("owner_id", sa.String(64), nullable=False),
        sa.Column("request_id", sa.String(32), nullable=False),
        sa.Column("item_id", sa.String(60), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("effective_mode", sa.String(20), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("is_cold_item", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("clicked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("liked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_impressions_owner", "recommendation_impressions", ["owner_id"])
    op.create_index("ix_impressions_item", "recommendation_impressions", ["item_id"])


def downgrade():
    op.drop_index("ix_impressions_item", table_name="recommendation_impressions")
    op.drop_index("ix_impressions_owner", table_name="recommendation_impressions")
    op.drop_table("recommendation_impressions")
    op.drop_table("recommendation_policies")
    op.drop_table("custom_catalog_items")
    with op.batch_alter_table("item_states") as batch:
        batch.drop_column("updated_at")
    with op.batch_alter_table("profiles") as batch:
        batch.drop_column("preferred_categories_json")
    op.drop_index("ix_auth_sessions_user_id", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_table("users")
