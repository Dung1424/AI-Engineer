"""Bảng dữ liệu; ràng buộc DB bảo vệ các bất biến quan trọng."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(String(32), primary_key=True)
    owner_id = Column(String(64), nullable=False, index=True)
    customer_id = Column(ForeignKey("users.id"), nullable=True, index=True)
    is_legacy = Column(Boolean, nullable=False, default=False, server_default="1")
    __table_args__ = (
        CheckConstraint(
            "is_legacy IN (0,1) AND ((is_legacy=1 AND customer_id IS NULL) OR (is_legacy=0 AND customer_id IS NOT NULL))",
            name="ck_conversation_owner",
        ),
        CheckConstraint(
            "revision >= 1 AND status IN ('active','waiting_staff','staff_active','resolved')",
            name="ck_conversation_status",
        ),
    )
    revision = Column(Integer, nullable=False, default=1, server_default="1")
    message_cursor = Column(Integer, nullable=False, default=0, server_default="0")
    bot_epoch = Column(Integer, nullable=False, default=0, server_default="0")
    title = Column(String(100), nullable=False)
    provider = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    created_at = Column(String(40), nullable=False)
    updated_at = Column(String(40), nullable=False)


class Turn(Base):
    __tablename__ = "turns"
    id = Column(String(32), primary_key=True)
    conversation_id = Column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_id = Column(String(80), nullable=False)
    request_hash = Column(String(64), nullable=False)
    status = Column(String(20), nullable=False)
    attempt_token = Column(String(32), nullable=False)
    lease_expires_at = Column(String(40), nullable=False)
    error_code = Column(String(60), nullable=True)
    error_message = Column(Text, nullable=True)
    sources_json = Column(Text, nullable=False, default="[]")
    reply_plan_json = Column(Text, nullable=False, default="{}", server_default="{}")
    trace_json = Column(Text, nullable=False, default="{}", server_default="{}")
    action_json = Column(Text, nullable=False, default="{}", server_default="{}")
    tool_calls = Column(Integer, nullable=False, default=0)
    model_rounds = Column(Integer, nullable=False, default=0)
    created_at = Column(String(40), nullable=False)
    completed_at = Column(String(40), nullable=True)
    __table_args__ = (
        UniqueConstraint("conversation_id", "request_id", name="uq_turn_request"),
        Index(
            "uq_running_turn",
            "conversation_id",
            unique=True,
            sqlite_where=text("status = 'running'"),
        ),
    )


class Message(Base):
    __tablename__ = "messages"
    id = Column(String(32), primary_key=True)
    conversation_id = Column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    turn_id = Column(ForeignKey("turns.id", ondelete="CASCADE"), nullable=True, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    rating = Column(Integer, nullable=True)
    created_at = Column(String(40), nullable=False)
    author_id = Column(ForeignKey("users.id", name="fk_message_author"), nullable=True)
    client_message_id = Column(String(80), nullable=True)
    sequence = Column(Integer, nullable=False)
    legacy = Column(Boolean, nullable=False, default=False, server_default="0")
    __table_args__ = (
        UniqueConstraint("conversation_id", "sequence", name="uq_message_sequence"),
        Index(
            "uq_turn_message",
            "turn_id",
            "role",
            unique=True,
            sqlite_where=text("turn_id IS NOT NULL"),
        ),
        Index(
            "uq_client_message",
            "conversation_id",
            "author_id",
            "client_message_id",
            unique=True,
            sqlite_where=text("author_id IS NOT NULL AND client_message_id IS NOT NULL"),
        ),
        CheckConstraint(
            "sequence > 0 AND legacy IN (0,1) AND ((role='user' AND client_message_id IS NOT NULL AND (author_id IS NOT NULL OR legacy=1)) OR (role='assistant' AND turn_id IS NOT NULL AND author_id IS NULL AND client_message_id IS NULL) OR (role='staff' AND turn_id IS NULL AND author_id IS NOT NULL AND client_message_id IS NOT NULL AND legacy=0) OR (role='system' AND turn_id IS NULL AND author_id IS NULL AND client_message_id IS NULL AND legacy=0))",
            name="ck_message_kind",
        ),
    )


class Order(Base):
    __tablename__ = "orders"
    code = Column(String(20), primary_key=True)
    email = Column(String(120), nullable=False)
    customer_id = Column(ForeignKey("users.id"), nullable=True, index=True)
    is_fixture = Column(Boolean, nullable=False, default=False, server_default="1")
    __table_args__ = (
        CheckConstraint("is_fixture IN (0,1)", name="ck_order_fixture"),
        CheckConstraint("total_vnd IS NULL OR total_vnd >= 0", name="ck_order_total"),
        CheckConstraint("shipping_fee >= 0", name="ck_order_shipping"),
        CheckConstraint(
            "fulfillment_status IN ('pending','confirmed','shipping','delivered','cancelled')",
            name="ck_order_fulfillment",
        ),
        CheckConstraint("payment_method IN ('cod','demo')", name="ck_order_payment_method"),
        CheckConstraint(
            "(payment_method='cod' AND payment_status='unpaid') OR (payment_method='demo' AND payment_status='simulated')",
            name="ck_order_payment_status",
        ),
        CheckConstraint("revision >= 1", name="ck_order_revision"),
    )
    status = Column(String(40), nullable=False)
    description = Column(Text, nullable=False)
    total = Column(String(30), nullable=False)
    expected_delivery = Column(String(80), nullable=False)
    total_vnd = Column(Integer, nullable=True)
    shipping_fee = Column(Integer, nullable=False, server_default="0", default=0)
    fulfillment_status = Column(
        String(20), nullable=False, server_default="pending", default="pending"
    )
    payment_method = Column(String(20), nullable=False, server_default="cod", default="cod")
    payment_status = Column(String(20), nullable=False, server_default="unpaid", default="unpaid")
    recipient_name = Column(String(100), nullable=False, server_default="", default="")
    phone = Column(String(30), nullable=False, server_default="", default="")
    address = Column(String(500), nullable=False, server_default="", default="")
    revision = Column(Integer, nullable=False, server_default="1", default=1)
    created_at = Column(String(40), nullable=False, server_default="", default="")
    updated_at = Column(String(40), nullable=False, server_default="", default="")


class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(String(32), primary_key=True)
    conversation_id = Column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(20), nullable=False)
    created_at = Column(String(40), nullable=False)

    assignee_id = Column(ForeignKey("users.id", name="fk_ticket_assignee"), nullable=True)
    revision = Column(Integer, nullable=False, default=1, server_default="1")
    updated_at = Column(String(40), nullable=False, default="", server_default="")
    assigned_at = Column(String(40), nullable=True)
    closed_at = Column(String(40), nullable=True)
    __table_args__ = (
        Index(
            "uq_active_ticket",
            "conversation_id",
            unique=True,
            sqlite_where=text("status IN ('waiting','assigned')"),
        ),
        CheckConstraint(
            "revision >= 1 AND status IN ('waiting','assigned','resolved','cancelled') AND ((status='waiting' AND assignee_id IS NULL) OR (status='assigned' AND assignee_id IS NOT NULL) OR status IN ('resolved','cancelled'))",
            name="ck_ticket_state",
        ),
    )


class SupportOperation(Base):
    __tablename__ = "support_operations"
    id = Column(String(32), primary_key=True)
    conversation_id = Column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    actor_id = Column(ForeignKey("users.id"), nullable=False)
    request_id = Column(String(80), nullable=False)
    fingerprint = Column(String(64), nullable=False)
    result_json = Column(Text, nullable=False)
    created_at = Column(String(40), nullable=False)
    __table_args__ = (UniqueConstraint("actor_id", "request_id", name="uq_support_operation"),)


class User(Base):
    __tablename__ = "users"
    id = Column(String(32), primary_key=True)
    email_normalized = Column(String(254), nullable=False)
    password_hash = Column(Text, nullable=False)
    role = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False)
    created_at = Column(String(40), nullable=False)
    __table_args__ = (
        UniqueConstraint("email_normalized", name="uq_user_email"),
        CheckConstraint("role IN ('customer','staff','admin')", name="ck_user_role"),
        CheckConstraint("status IN ('active','disabled')", name="ck_user_status"),
    )


class SessionRecord(Base):
    __tablename__ = "sessions"
    token_hash = Column(String(64), primary_key=True)
    phase = Column(String(20), nullable=False)
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    csrf_token = Column(String(64), nullable=False)
    created_at = Column(String(40), nullable=False)
    expires_at = Column(String(40), nullable=False, index=True)
    revoked_at = Column(String(40), nullable=True)
    __table_args__ = (
        CheckConstraint(
            "(phase='preauth' AND user_id IS NULL) OR (phase='authenticated' AND user_id IS NOT NULL)",
            name="ck_session_phase",
        ),
    )


class Product(Base):
    __tablename__ = "products"
    id = Column(String(32), primary_key=True)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=False)
    image_url = Column(String(1000), nullable=False)
    price_vnd = Column(Integer, nullable=False)
    active = Column(Boolean, nullable=False)
    revision = Column(Integer, nullable=False, default=1)
    created_at = Column(String(40), nullable=False)
    updated_at = Column(String(40), nullable=False)
    __table_args__ = (
        CheckConstraint("price_vnd > 0 AND price_vnd <= 100000000", name="ck_product_price"),
        CheckConstraint("active IN (0,1)", name="ck_product_active"),
    )


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(String(32), primary_key=True)
    order_code = Column(ForeignKey("orders.code"), nullable=False, index=True)
    product_id = Column(ForeignKey("products.id"), nullable=False)
    name = Column(String(120), nullable=False)
    price_vnd = Column(Integer, nullable=False)
    quantity = Column(Integer, nullable=False)
    __table_args__ = (
        UniqueConstraint("order_code", "product_id", name="uq_order_product"),
        CheckConstraint("quantity BETWEEN 1 AND 99 AND price_vnd > 0", name="ck_order_item"),
    )


class CheckoutRequest(Base):
    __tablename__ = "checkout_requests"
    customer_id = Column(ForeignKey("users.id"), primary_key=True)
    request_id = Column(String(80), primary_key=True)
    request_hash = Column(String(64), nullable=False)
    order_code = Column(ForeignKey("orders.code"), nullable=False, unique=True)


class Policy(Base):
    __tablename__ = "policies"
    code = Column(String(40), primary_key=True)
    published_revision = Column(Integer, nullable=True)
    revision = Column(Integer, nullable=False, default=1)


class PolicyRevision(Base):
    __tablename__ = "policy_revisions"
    id = Column(String(32), primary_key=True)
    policy_code = Column(ForeignKey("policies.code"), nullable=False)
    number = Column(Integer, nullable=False)
    title = Column(String(120), nullable=False)
    sections_json = Column(Text, nullable=False)
    author_id = Column(ForeignKey("users.id"), nullable=True)
    created_at = Column(String(40), nullable=False)
    __table_args__ = (UniqueConstraint("policy_code", "number", name="uq_policy_number"),)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id = Column(String(32), primary_key=True)
    actor_id = Column(ForeignKey("users.id"), nullable=False)
    action = Column(String(60), nullable=False)
    resource = Column(String(120), nullable=False)
    created_at = Column(String(40), nullable=False)
