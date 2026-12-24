"""Khởi tạo 5 bảng cho Mây Voice: orders, calls, turns, appointments, refund_requests."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "orders",
        sa.Column("owner", sa.String(64), primary_key=True),
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("resolution_status", sa.String(32), nullable=False, server_default="none"),
        sa.Column("refund_amount_vnd", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "calls",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("owner", sa.String(64), nullable=False),
        sa.Column("caller_name", sa.String(80), nullable=False),
        sa.Column("mode", sa.String(32), nullable=False),
        sa.Column("voice", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("barge_in_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("transferred_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("ended_at", sa.String(40), nullable=False, server_default=""),
    )
    op.create_index("ix_calls_owner", "calls", ["owner"])
    op.create_table(
        "turns",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("call_id", sa.String(64), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("spoken_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("interrupted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tool_calls_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("security_flags_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("latency_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_turns_call_id", "turns", ["call_id"])
    op.create_table(
        "appointments",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("owner", sa.String(64), nullable=False),
        sa.Column("call_id", sa.String(64), nullable=False),
        sa.Column("customer_name", sa.String(80), nullable=False),
        sa.Column("phone", sa.String(24), nullable=False),
        sa.Column("slot", sa.String(64), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="confirmed"),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_appointments_owner", "appointments", ["owner"])
    op.create_index("ix_appointments_call_id", "appointments", ["call_id"])
    op.create_table(
        "refund_requests",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("owner", sa.String(64), nullable=False),
        sa.Column("call_id", sa.String(64), nullable=False),
        sa.Column("order_id", sa.String(32), nullable=False),
        sa.Column("amount_vnd", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending_approval"),
        sa.Column("created_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_refund_requests_owner", "refund_requests", ["owner"])
    op.create_index("ix_refund_requests_call_id", "refund_requests", ["call_id"])


def downgrade():
    op.drop_table("refund_requests")
    op.drop_table("appointments")
    op.drop_table("turns")
    op.drop_table("calls")
    op.drop_table("orders")
