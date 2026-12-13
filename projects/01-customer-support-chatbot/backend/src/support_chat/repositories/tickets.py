"""Hỗ trợ hai chiều; quyền, revision và idempotency cùng transaction SQLite."""

import hashlib
import json
import uuid

from sqlalchemy import and_, func, or_, select, text

from support_chat.database import write_transaction
from support_chat.domain.errors import AppError, ConflictError, NotFoundError
from support_chat.repositories.conversations import (
    conversation_data,
    detail_data,
    latest_ticket,
    message_data,
    owned_conversation,
    ticket_data,
    timestamp,
)
from support_chat.repositories.messages import append_message
from support_chat.repositories.models import (
    Conversation,
    Message,
    SupportOperation,
    Ticket,
    Turn,
    User,
)
from support_chat.repositories.sessions import validate_actor


def staff_actor(session, actor):
    validate_actor(session, actor)
    if actor.role not in {"staff", "admin"}:
        raise AppError("role_not_allowed", "Khu hỗ trợ dành cho nhân viên và quản trị viên.", 403)


def change_mode(session, conversation, status, content):
    conversation.status = status
    conversation.revision += 1
    conversation.bot_epoch += 1
    for turn in session.scalars(
        select(Turn).where(Turn.conversation_id == conversation.id, Turn.status == "running")
    ):
        turn.status = "cancelled"
        turn.error_code = "turn_cancelled"
        turn.error_message = "Lượt bot đã dừng vì hội thoại chuyển chế độ hỗ trợ."
        turn.completed_at = timestamp()
    append_message(session, conversation, "system", content)


def check_revision(row, expected):
    if expected is not None and row.revision != expected:
        raise ConflictError(
            "revision_conflict", "Yêu cầu vừa được cập nhật. Tải lại trước khi thao tác."
        )


def can_handle(ticket, actor):
    if ticket.status != "assigned":
        raise ConflictError(
            "ticket_not_assigned", "Cần tiếp nhận yêu cầu trước khi trả lời hoặc kết thúc."
        )
    if actor.role != "admin" and ticket.assignee_id != actor.user_id:
        raise AppError(
            "not_assignee",
            "Chỉ nhân viên đã tiếp nhận hoặc quản trị viên được xử lý yêu cầu này.",
            403,
        )


class TicketRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def _replay(self, session, actor, request_id, conversation_id, action, payload):
        material = json.dumps(
            [conversation_id, action, payload], sort_keys=True, ensure_ascii=False
        )
        fingerprint = hashlib.sha256(material.encode()).hexdigest()
        old = session.scalar(
            select(SupportOperation).where(
                SupportOperation.actor_id == actor.user_id,
                SupportOperation.request_id == request_id,
            )
        )
        if old:
            if old.fingerprint != fingerprint:
                raise ConflictError("idempotency_conflict", "Mã yêu cầu đã dùng cho thao tác khác.")
            return fingerprint, json.loads(old.result_json)
        return fingerprint, None

    def _save(self, session, actor, request_id, conversation_id, fingerprint, result):
        session.add(
            SupportOperation(
                id=uuid.uuid4().hex,
                actor_id=actor.user_id,
                request_id=request_id,
                conversation_id=conversation_id,
                fingerprint=fingerprint,
                result_json=json.dumps(result, ensure_ascii=False),
                created_at=timestamp(),
            )
        )
        session.flush()
        return result

    def handoff(self, conversation_id, owner_id, reason, actor, request_id, expected_revision=None):
        with write_transaction(self.session_factory) as session:
            validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            fingerprint, replay = self._replay(
                session, actor, request_id, conversation_id, "handoff", [reason, expected_revision]
            )
            if replay is not None:
                return replay
            check_revision(conversation, expected_revision)
            ticket = latest_ticket(session, conversation_id)
            if conversation.status not in {"waiting_staff", "staff_active"}:
                ticket = Ticket(
                    id=uuid.uuid4().hex,
                    conversation_id=conversation_id,
                    reason=reason,
                    status="waiting",
                    created_at=timestamp(),
                    updated_at=timestamp(),
                    revision=1,
                )
                session.add(ticket)
                change_mode(
                    session,
                    conversation,
                    "waiting_staff",
                    "Khách đã yêu cầu nhân viên hỗ trợ. Bot tạm dừng; bạn có thể gửi thêm thông tin trong lúc chờ.",
                )
            return self._save(
                session, actor, request_id, conversation_id, fingerprint, ticket_data(ticket)
            )

    def resume(self, conversation_id, owner_id, actor, request_id, expected_revision=None):
        with write_transaction(self.session_factory) as session:
            validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            fingerprint, replay = self._replay(
                session, actor, request_id, conversation_id, "resume", [expected_revision]
            )
            if replay is not None:
                return replay
            check_revision(conversation, expected_revision)
            if conversation.status == "staff_active":
                raise ConflictError(
                    "staff_active", "Nhân viên đang hỗ trợ. Hãy nhờ nhân viên chuyển lại chatbot."
                )
            if conversation.status != "active":
                ticket = latest_ticket(session, conversation_id)
                if ticket and ticket.status == "waiting":
                    ticket.status = "cancelled"
                    ticket.closed_at = ticket.updated_at = timestamp()
                    ticket.revision += 1
                change_mode(session, conversation, "active", "Khách đã quay lại chatbot.")
            return self._save(
                session,
                actor,
                request_id,
                conversation_id,
                fingerprint,
                conversation_data(conversation),
            )

    def customer_message(self, conversation_id, owner_id, content, request_id, actor):
        with write_transaction(self.session_factory) as session:
            validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            fingerprint, replay = self._replay(
                session, actor, request_id, conversation_id, "customer_message", [content]
            )
            if replay is not None:
                return replay
            old = session.scalar(
                select(Message).where(
                    Message.conversation_id == conversation_id,
                    Message.author_id == actor.user_id,
                    Message.client_message_id == request_id,
                )
            )
            if old and old.turn_id:
                # TurnRepository xử lý replay/cancelled, không tạo một tin người thứ hai.
                return None
            if conversation.status == "active":
                return None
            if conversation.status == "resolved":
                raise ConflictError(
                    "conversation_resolved",
                    "Hỗ trợ đã kết thúc. Chọn chatbot hoặc tạo yêu cầu hỗ trợ mới để tiếp tục.",
                )
            message = append_message(
                session,
                conversation,
                "user",
                content,
                author_id=actor.user_id,
                client_message_id=request_id,
            )
            result = {
                "turn_id": None,
                "request_id": request_id,
                "replayed": False,
                "message": message_data(message),
            }
            return self._save(session, actor, request_id, conversation_id, fingerprint, result)

    def inbox(self, actor, view, cursor=None, limit=20):
        with self.session_factory() as session:
            session.execute(text("BEGIN"))
            staff_actor(session, actor)
            filters = {
                "waiting": Ticket.status == "waiting",
                "mine": and_(
                    Ticket.status == "assigned",
                    True if actor.role == "admin" else Ticket.assignee_id == actor.user_id,
                ),
                "closed": Ticket.status.in_(["resolved", "cancelled"]),
            }
            base = (
                select(Ticket, Conversation, User.email_normalized)
                .join(Conversation, Conversation.id == Ticket.conversation_id)
                .join(User, User.id == Conversation.customer_id)
                .where(Conversation.is_legacy.is_(False))
            )
            counts = {
                key: session.scalar(
                    select(func.count()).select_from(base.where(condition).subquery())
                )
                for key, condition in filters.items()
            }
            query = base.where(filters[view])
            if cursor:
                try:
                    created, identifier = cursor.split("|", 1)
                    if len(created) > 40 or len(identifier) != 32:
                        raise ValueError()
                except ValueError as exc:
                    raise AppError("invalid_cursor", "Mốc phân trang chưa hợp lệ.", 422) from exc
                query = query.where(
                    or_(
                        Ticket.created_at < created,
                        and_(Ticket.created_at == created, Ticket.id < identifier),
                    )
                )
            rows = session.execute(
                query.order_by(Ticket.created_at.desc(), Ticket.id.desc()).limit(limit + 1)
            ).all()
            more = len(rows) > limit
            rows = rows[:limit]
            return {
                "items": [
                    {
                        **ticket_data(t),
                        "title": c.title,
                        "customer_email": email,
                        "conversation_status": c.status,
                    }
                    for t, c, email in rows
                ],
                "counts": counts,
                "next_cursor": rows[-1][0].created_at + "|" + rows[-1][0].id if more else None,
            }

    def _ticket(self, session, ticket_id, actor):
        staff_actor(session, actor)
        ticket = session.get(Ticket, ticket_id)
        conversation = session.get(Conversation, ticket.conversation_id) if ticket else None
        if not conversation or conversation.is_legacy:
            raise NotFoundError()
        return ticket, conversation

    def detail(self, ticket_id, actor, after=None, limit=100):
        with self.session_factory() as session:
            session.execute(text("BEGIN"))
            ticket, conversation = self._ticket(session, ticket_id, actor)
            return {
                **detail_data(session, conversation, after, limit),
                "selected_ticket": ticket_data(ticket),
            }

    def customer_events(self, conversation_id, owner_id, actor, after, limit):
        with self.session_factory() as session:
            session.execute(text("BEGIN"))
            validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            return detail_data(session, conversation, after, limit)

    def handle(
        self, ticket_id, actor, action, request_id, expected_revision, content=None, mode=None
    ):
        with write_transaction(self.session_factory) as session:
            ticket, conversation = self._ticket(session, ticket_id, actor)
            fingerprint, replay = self._replay(
                session,
                actor,
                request_id,
                conversation.id,
                action,
                [ticket_id, expected_revision, content, mode],
            )
            if replay is not None:
                return replay
            check_revision(ticket, expected_revision)
            if action == "claim":
                if ticket.status != "waiting" or conversation.status != "waiting_staff":
                    raise ConflictError(
                        "ticket_taken", "Yêu cầu đã có người nhận hoặc không còn chờ."
                    )
                ticket.status = "assigned"
                ticket.assignee_id = actor.user_id
                ticket.assigned_at = timestamp()
                change_mode(
                    session,
                    conversation,
                    "staff_active",
                    "Nhân viên đã tiếp nhận và đang hỗ trợ bạn.",
                )
            else:
                can_handle(ticket, actor)
                if conversation.status != "staff_active":
                    raise ConflictError(
                        "ticket_inactive", "Yêu cầu không còn trong phiên hỗ trợ đang mở."
                    )
                if action == "message":
                    append_message(
                        session,
                        conversation,
                        "staff",
                        content,
                        author_id=actor.user_id,
                        client_message_id=request_id,
                    )
                elif action == "resolve":
                    ticket.status = "resolved"
                    ticket.closed_at = timestamp()
                    change_mode(
                        session,
                        conversation,
                        "active" if mode == "bot" else "resolved",
                        "Nhân viên đã chuyển cuộc trò chuyện về chatbot."
                        if mode == "bot"
                        else "Nhân viên đã kết thúc hỗ trợ. Bạn có thể quay lại chatbot hoặc tạo yêu cầu hỗ trợ mới.",
                    )
                else:
                    raise ValueError("Thao tác hỗ trợ chưa được định nghĩa.")
            ticket.revision += 1
            ticket.updated_at = timestamp()
            session.flush()
            return self._save(
                session, actor, request_id, conversation.id, fingerprint, ticket_data(ticket)
            )
