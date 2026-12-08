"""CRUD hội thoại có phạm vi phiên trình duyệt; không có logic gọi model."""

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from support_chat.database import write_transaction
from support_chat.domain.errors import ConflictError, NotFoundError
from support_chat.repositories.models import Conversation, Message, Ticket, Turn


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def owned_conversation(session, conversation_id, owner_id):
    conversation = session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.owner_id == owner_id
        )
    )
    if conversation is None:
        raise NotFoundError()
    return conversation


def conversation_data(conversation):
    return {
        key: getattr(conversation, key)
        for key in ["id", "title", "provider", "status", "created_at", "updated_at"]
    }


def message_data(message, turn):
    data = {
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

    def create(self, owner_id, provider):
        with write_transaction(self.session_factory) as session:
            now = timestamp()
            conversation = Conversation(
                id=uuid.uuid4().hex,
                owner_id=owner_id,
                title="Cuộc trò chuyện mới",
                provider=provider,
                status="active",
                created_at=now,
                updated_at=now,
            )
            session.add(conversation)
            session.flush()
            return conversation_data(conversation)

    def list(self, owner_id, limit, offset):
        with self.session_factory() as session:
            condition = Conversation.owner_id == owner_id
            total = session.scalar(select(func.count()).select_from(Conversation).where(condition))
            rows = session.scalars(
                select(Conversation)
                .where(condition)
                .order_by(Conversation.updated_at.desc(), Conversation.id)
                .limit(limit)
                .offset(offset)
            )
            return {"items": [conversation_data(row) for row in rows], "total": total}

    def detail(self, conversation_id, owner_id):
        with self.session_factory() as session:
            conversation = owned_conversation(session, conversation_id, owner_id)
            rows = session.execute(
                select(Message, Turn)
                .join(Turn, Message.turn_id == Turn.id)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at, Message.id)
            )
            messages = [message_data(message, turn) for message, turn in rows]
            ticket = session.scalar(select(Ticket).where(Ticket.conversation_id == conversation_id))
            return {
                **conversation_data(conversation),
                "messages": messages,
                "ticket": {"id": ticket.id, "reason": ticket.reason, "status": ticket.status}
                if ticket
                else None,
            }

    def rename(self, conversation_id, owner_id, title):
        with write_transaction(self.session_factory) as session:
            conversation = owned_conversation(session, conversation_id, owner_id)
            conversation.title = title
            conversation.updated_at = timestamp()
            return conversation_data(conversation)

    def delete(self, conversation_id, owner_id):
        with write_transaction(self.session_factory) as session:
            conversation = owned_conversation(session, conversation_id, owner_id)
            assert_no_running_turn(session, conversation_id)
            session.delete(conversation)

    def handoff(self, conversation_id, owner_id, reason):
        with write_transaction(self.session_factory) as session:
            conversation = owned_conversation(session, conversation_id, owner_id)
            assert_no_running_turn(session, conversation_id)
            ticket = session.scalar(select(Ticket).where(Ticket.conversation_id == conversation_id))
            if ticket is None:
                ticket = Ticket(
                    id=uuid.uuid4().hex,
                    conversation_id=conversation_id,
                    reason=reason,
                    status="open",
                    created_at=timestamp(),
                )
                session.add(ticket)
            elif ticket.status != "open":
                ticket.status = "open"
                ticket.reason = reason
                ticket.created_at = timestamp()
            conversation.status = "handoff"
            conversation.updated_at = timestamp()
            return {"id": ticket.id, "reason": ticket.reason, "status": ticket.status}

    def resume(self, conversation_id, owner_id):
        with write_transaction(self.session_factory) as session:
            conversation = owned_conversation(session, conversation_id, owner_id)
            conversation.status = "active"
            conversation.updated_at = timestamp()
            ticket = session.scalar(select(Ticket).where(Ticket.conversation_id == conversation_id))
            if ticket:
                ticket.status = "closed"
            return conversation_data(conversation)

    def feedback(self, conversation_id, message_id, owner_id, rating):
        with write_transaction(self.session_factory) as session:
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
