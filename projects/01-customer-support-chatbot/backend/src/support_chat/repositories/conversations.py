"""CRUD hội thoại có phạm vi phiên trình duyệt; không có logic gọi model."""

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select, text

from support_chat.database import write_transaction
from support_chat.domain.errors import ConflictError, NotFoundError
from support_chat.repositories.models import Conversation, Message, Ticket, Turn
from support_chat.repositories.sessions import validate_actor


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def owned_conversation(session, conversation_id, owner_id):
    conversation = session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.customer_id == owner_id,
            Conversation.is_legacy.is_(False),
        )
    )
    if conversation is None:
        raise NotFoundError()
    return conversation


def conversation_data(conversation):
    return {
        key: getattr(conversation, key)
        for key in ["id", "title", "provider", "status", "created_at", "updated_at", "revision"]
    }


def message_data(message, turn=None):
    if turn is None:
        return {
            "id": message.id,
            "turn_id": None,
            "request_id": message.client_message_id or message.id,
            "role": message.role,
            "content": message.content,
            "rating": None,
            "created_at": message.created_at,
            "turn_status": "completed",
            "error_code": None,
            "error_message": None,
            "sources": [],
            "tool_calls": 0,
            "model_rounds": 0,
            "action": None,
            "sequence": message.sequence,
            "author_id": message.author_id,
        }
    data = {
        "sequence": message.sequence,
        "author_id": message.author_id,
        "id": message.id,
        "turn_id": turn.id,
        "request_id": turn.request_id,
        "role": message.role,
        "content": message.content,
        "rating": message.rating,
        "created_at": message.created_at,
        "turn_status": turn.status,
        "error_code": turn.error_code,
        "error_message": turn.error_message,
        "sources": json.loads(turn.sources_json) if message.role == "assistant" else [],
        "tool_calls": turn.tool_calls if message.role == "assistant" else 0,
        "model_rounds": turn.model_rounds if message.role == "assistant" else 0,
        "action": json.loads(turn.action_json) or None,
    }
    # Dùng turn đã join, không truy vấn lại từng tin nhắn.
    if turn.status == "running" and turn.lease_expires_at <= timestamp():
        data.update(
            turn_status="failed",
            error_code="turn_expired",
            error_message="Lượt trả lời trước bị gián đoạn. Bạn có thể thử lại.",
        )
    return data


def assert_no_running_turn(session, conversation_id):
    running = session.scalar(
        select(Turn).where(Turn.conversation_id == conversation_id, Turn.status == "running")
    )
    if running and running.lease_expires_at > timestamp():
        raise ConflictError(
            "turn_in_progress", "Đang có câu trả lời được xử lý. Chờ hoàn tất rồi thử lại."
        )
    if running:
        running.status = "failed"
        running.error_code = "turn_expired"
        running.error_message = "Lượt trả lời trước bị gián đoạn. Bạn có thể thử lại."
        session.flush()


class ConversationRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def create(self, owner_id, provider, actor=None):
        with write_transaction(self.session_factory) as session:
            if actor is not None:
                validate_actor(session, actor)
            now = timestamp()
            conversation = Conversation(
                id=uuid.uuid4().hex,
                owner_id=owner_id,
                customer_id=owner_id,
                is_legacy=False,
                title="Cuộc trò chuyện mới",
                provider=provider,
                status="active",
                created_at=now,
                updated_at=now,
            )
            session.add(conversation)
            session.flush()
            return conversation_data(conversation)

    def list(self, owner_id, limit, offset, actor=None):
        with self.session_factory() as session:
            session.execute(text("BEGIN"))
            if actor is not None:
                validate_actor(session, actor)
            condition = (Conversation.customer_id == owner_id) & Conversation.is_legacy.is_(False)
            total = session.scalar(select(func.count()).select_from(Conversation).where(condition))
            rows = session.scalars(
                select(Conversation)
                .where(condition)
                .order_by(Conversation.updated_at.desc(), Conversation.id)
                .limit(limit)
                .offset(offset)
            )
            return {"items": [conversation_data(row) for row in rows], "total": total}

    def detail(self, conversation_id, owner_id, actor=None):
        with self.session_factory() as session:
            session.execute(text("BEGIN"))
            if actor is not None:
                validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            return detail_data(session, conversation)

    def rename(self, conversation_id, owner_id, title, actor=None):
        with write_transaction(self.session_factory) as session:
            if actor is not None:
                validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            conversation.title = title
            conversation.updated_at = timestamp()
            return conversation_data(conversation)

    def delete(self, conversation_id, owner_id, actor=None):
        with write_transaction(self.session_factory) as session:
            if actor is not None:
                validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            assert_no_running_turn(session, conversation_id)
            session.delete(conversation)

    def feedback(self, conversation_id, message_id, owner_id, rating, actor=None):
        with write_transaction(self.session_factory) as session:
            if actor is not None:
                validate_actor(session, actor)
            owned_conversation(session, conversation_id, owner_id)
            message = session.scalar(
                select(Message).where(
                    Message.id == message_id,
                    Message.conversation_id == conversation_id,
                    Message.role == "assistant",
                )
            )
            if message is None:
                raise NotFoundError()
            message.rating = rating
            return {"id": message.id, "rating": message.rating}


def ticket_data(ticket):
    return {
        key: getattr(ticket, key)
        for key in [
            "id",
            "conversation_id",
            "reason",
            "status",
            "assignee_id",
            "revision",
            "created_at",
            "updated_at",
            "assigned_at",
            "closed_at",
        ]
    }


def latest_ticket(session, conversation_id):
    return session.scalar(
        select(Ticket)
        .where(Ticket.conversation_id == conversation_id)
        .order_by(Ticket.created_at.desc(), Ticket.id.desc())
        .limit(1)
    )


def detail_data(session, conversation, after=None, limit=100):
    query = (
        select(Message, Turn)
        .outerjoin(Turn, Message.turn_id == Turn.id)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.sequence)
    )
    if after is not None:
        query = query.where(Message.sequence > after).limit(limit + 1)
    rows = session.execute(query).all()
    has_more = after is not None and len(rows) > limit
    if after is not None:
        rows = rows[:limit]
    ticket = latest_ticket(session, conversation.id)
    return {
        **conversation_data(conversation),
        "messages": [message_data(message, turn) for message, turn in rows],
        "ticket": ticket_data(ticket) if ticket else None,
        "cursor": (rows[-1][0].sequence if rows else after or 0)
        if after is not None
        else conversation.message_cursor,
        "has_more": has_more,
        "turn_updates": [
            {
                "turn_id": row.id,
                "turn_status": row.status,
                "error_code": row.error_code,
                "error_message": row.error_message,
            }
            for row in session.scalars(select(Turn).where(Turn.conversation_id == conversation.id))
        ],
    }
