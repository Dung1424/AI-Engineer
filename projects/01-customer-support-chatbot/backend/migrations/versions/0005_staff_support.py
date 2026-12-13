"""Lịch sử hỗ trợ, tin không qua model và khóa chống thao tác trùng."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("UPDATE conversations SET status='waiting_staff' WHERE status='handoff'")
    op.execute(
        "ALTER TABLE conversations ADD COLUMN revision INTEGER NOT NULL DEFAULT 1 CONSTRAINT ck_conversation_status CHECK (revision >= 1 AND status IN ('active','waiting_staff','staff_active','resolved'))"
    )
    op.add_column(
        "conversations",
        sa.Column("message_cursor", sa.Integer(), nullable=False, server_default="0"),
    )
    # Chỉ rebuild bảng lá, không đổi tên/xóa conversations hoặc turns có bảng con.
    with op.batch_alter_table("messages") as batch:
        batch.alter_column("turn_id", existing_type=sa.String(32), nullable=True)
        batch.add_column(
            sa.Column(
                "author_id", sa.String(32), sa.ForeignKey("users.id", name="fk_message_author")
            )
        )
        batch.add_column(sa.Column("client_message_id", sa.String(80)))
        batch.add_column(sa.Column("sequence", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("legacy", sa.Boolean(), nullable=False, server_default="0"))
        batch.drop_constraint("uq_turn_role", type_="unique")
    op.execute(
        "UPDATE messages SET legacy=(SELECT is_legacy FROM conversations WHERE conversations.id=messages.conversation_id)"
    )
    op.execute(
        "UPDATE messages SET author_id=(SELECT customer_id FROM conversations WHERE conversations.id=messages.conversation_id), client_message_id=(SELECT request_id FROM turns WHERE turns.id=messages.turn_id) WHERE role='user'"
    )
    op.execute(
        "WITH ranked AS (SELECT id, ROW_NUMBER() OVER (PARTITION BY conversation_id ORDER BY created_at,id) AS n FROM messages) UPDATE messages SET sequence=(SELECT n FROM ranked WHERE ranked.id=messages.id)"
    )
    op.execute(
        "UPDATE conversations SET message_cursor=(SELECT COUNT(*) FROM messages WHERE messages.conversation_id=conversations.id)"
    )
    with op.batch_alter_table("messages") as batch:
        batch.alter_column("sequence", existing_type=sa.Integer(), nullable=False)
        batch.create_unique_constraint("uq_message_sequence", ["conversation_id", "sequence"])
        batch.create_check_constraint(
            "ck_message_kind",
            "sequence > 0 AND legacy IN (0,1) AND ((role='user' AND client_message_id IS NOT NULL AND (author_id IS NOT NULL OR legacy=1)) OR (role='assistant' AND turn_id IS NOT NULL AND author_id IS NULL AND client_message_id IS NULL) OR (role='staff' AND turn_id IS NULL AND author_id IS NOT NULL AND client_message_id IS NOT NULL AND legacy=0) OR (role='system' AND turn_id IS NULL AND author_id IS NULL AND client_message_id IS NULL AND legacy=0))",
        )
    op.create_index(
        "uq_turn_message",
        "messages",
        ["turn_id", "role"],
        unique=True,
        sqlite_where=sa.text("turn_id IS NOT NULL"),
    )
    op.create_index(
        "uq_client_message",
        "messages",
        ["conversation_id", "author_id", "client_message_id"],
        unique=True,
        sqlite_where=sa.text("author_id IS NOT NULL AND client_message_id IS NOT NULL"),
    )
    # UNIQUE cũ của tickets không có tên; naming_convention chỉ dùng khi reflect.
    with op.batch_alter_table(
        "tickets", naming_convention={"uq": "uq_%(table_name)s_%(column_0_name)s"}
    ) as batch:
        batch.drop_constraint("uq_tickets_conversation_id", type_="unique")
        batch.add_column(
            sa.Column(
                "assignee_id", sa.String(32), sa.ForeignKey("users.id", name="fk_ticket_assignee")
            )
        )
        batch.add_column(sa.Column("revision", sa.Integer(), nullable=False, server_default="1"))
        batch.add_column(sa.Column("updated_at", sa.String(40), nullable=False, server_default=""))
        batch.add_column(sa.Column("assigned_at", sa.String(40)))
        batch.add_column(sa.Column("closed_at", sa.String(40)))
    op.execute(
        "UPDATE tickets SET status=CASE WHEN status='open' THEN 'waiting' ELSE 'resolved' END, updated_at=created_at"
    )
    with op.batch_alter_table("tickets") as batch:
        batch.create_check_constraint(
            "ck_ticket_state",
            "revision >= 1 AND status IN ('waiting','assigned','resolved','cancelled') AND ((status='waiting' AND assignee_id IS NULL) OR (status='assigned' AND assignee_id IS NOT NULL) OR status IN ('resolved','cancelled'))",
        )
    op.create_index(
        "uq_active_ticket",
        "tickets",
        ["conversation_id"],
        unique=True,
        sqlite_where=sa.text("status IN ('waiting','assigned')"),
    )
    op.create_table(
        "support_operations",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "conversation_id",
            sa.String(32),
            sa.ForeignKey("conversations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("actor_id", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("result_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.UniqueConstraint("actor_id", "request_id", name="uq_support_operation"),
    )


def downgrade():
    raise RuntimeError("Không hạ migration lịch sử hỗ trợ; phục hồi backup đã kiểm.")
