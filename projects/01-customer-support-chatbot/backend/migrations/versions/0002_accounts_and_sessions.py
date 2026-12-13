"""Thêm danh tính/phiên, giữ nguyên dữ liệu ẩn danh dưới nhãn legacy."""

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
        sa.Column("email_normalized", sa.String(254), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.UniqueConstraint("email_normalized", name="uq_user_email"),
        sa.CheckConstraint("role IN ('customer','staff','admin')", name="ck_user_role"),
        sa.CheckConstraint("status IN ('active','disabled')", name="ck_user_status"),
    )
    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("phase", sa.String(20), nullable=False),
        sa.Column("user_id", sa.String(32), sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("csrf_token", sa.String(64), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("expires_at", sa.String(40), nullable=False),
        sa.Column("revoked_at", sa.String(40)),
        sa.CheckConstraint(
            "(phase='preauth' AND user_id IS NULL) OR "
            "(phase='authenticated' AND user_id IS NOT NULL)",
            name="ck_session_phase",
        ),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_expires_at", "sessions", ["expires_at"])
    # ADD COLUMN giữ các FK của turns/messages/tickets trỏ vào bảng hiện có.
    op.execute("ALTER TABLE conversations ADD COLUMN customer_id VARCHAR(32) REFERENCES users(id)")
    op.execute(
        "ALTER TABLE conversations ADD COLUMN is_legacy BOOLEAN NOT NULL DEFAULT 1 "
        "CONSTRAINT ck_conversation_owner CHECK (is_legacy IN (0,1) AND "
        "((is_legacy=1 AND customer_id IS NULL) OR (is_legacy=0 AND customer_id IS NOT NULL)))"
    )
    op.create_index("ix_conversations_customer_id", "conversations", ["customer_id"])
    op.execute("ALTER TABLE orders ADD COLUMN customer_id VARCHAR(32) REFERENCES users(id)")
    op.execute(
        "ALTER TABLE orders ADD COLUMN is_fixture BOOLEAN NOT NULL DEFAULT 1 "
        "CONSTRAINT ck_order_fixture CHECK (is_fixture IN (0,1))"
    )
    op.create_index("ix_orders_customer_id", "orders", ["customer_id"])


def downgrade():
    raise RuntimeError("Không hạ migration có dữ liệu tài khoản; phục hồi bản backup đã kiểm.")
