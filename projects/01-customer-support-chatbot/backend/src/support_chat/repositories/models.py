"""Bảng dữ liệu; ràng buộc DB bảo vệ các bất biến quan trọng."""

from sqlalchemy import Column, ForeignKey, Index, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(String(32), primary_key=True)
    owner_id = Column(String(64), nullable=False, index=True)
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
    turn_id = Column(ForeignKey("turns.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    rating = Column(Integer, nullable=True)
    created_at = Column(String(40), nullable=False)
    __table_args__ = (UniqueConstraint("turn_id", "role", name="uq_turn_role"),)


class Order(Base):
    __tablename__ = "orders"
    code = Column(String(20), primary_key=True)
    email = Column(String(120), nullable=False)
    status = Column(String(40), nullable=False)
    description = Column(Text, nullable=False)
    total = Column(String(30), nullable=False)
    expected_delivery = Column(String(80), nullable=False)


class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(String(32), primary_key=True)
    conversation_id = Column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    reason = Column(Text, nullable=False)
    status = Column(String(20), nullable=False)
    created_at = Column(String(40), nullable=False)
