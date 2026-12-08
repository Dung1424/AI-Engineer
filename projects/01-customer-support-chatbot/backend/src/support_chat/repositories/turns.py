"""Reserve → gọi model ngoài transaction → finalize; retry giữ nguyên user message."""

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from support_chat.database import write_transaction
from support_chat.domain.entities import Reservation
from support_chat.domain.errors import ConflictError
from support_chat.repositories.conversations import (
    assert_no_running_turn,
    message_data,
    owned_conversation,
    timestamp,
)
from support_chat.repositories.models import Message, Turn


class TurnRepository:
    def __init__(self, session_factory, lease_seconds):
        self.session_factory = session_factory
        self.lease_seconds = lease_seconds

    def reserve(self, conversation_id, owner_id, request_id, content):
        fingerprint = hashlib.sha256(content.encode("utf-8")).hexdigest()
        with write_transaction(self.session_factory) as session:
            conversation = owned_conversation(session, conversation_id, owner_id)
            turn = session.scalar(
                select(Turn).where(
                    Turn.conversation_id == conversation_id, Turn.request_id == request_id
                )
            )
            if turn and turn.request_hash != fingerprint:
                raise ConflictError("idempotency_conflict", "Mã yêu cầu đã dùng cho tin nhắn khác.")
            if turn and turn.status == "completed":
                reply = self._reply(session, turn, replayed=True)
                return Reservation(turn.id, turn.attempt_token, [], conversation.provider, reply)
            if conversation.status != "active":
                raise ConflictError(
                    "conversation_on_hold",
                    "Cuộc trò chuyện đang chờ nhân viên. Chọn quay lại chatbot để tiếp tục.",
                )
            assert_no_running_turn(session, conversation_id)
            if turn is None:
                count = session.scalar(
                    select(func.count())
                    .select_from(Turn)
                    .where(Turn.conversation_id == conversation_id)
                )
                if count >= 100:
                    raise ConflictError(
                        "conversation_full",
                        "Cuộc trò chuyện đã đủ 100 lượt. Hãy tạo cuộc trò chuyện mới.",
                    )
                turn = Turn(
                    id=uuid.uuid4().hex,
                    conversation_id=conversation_id,
                    request_id=request_id,
                    request_hash=fingerprint,
                    status="running",
                    attempt_token=uuid.uuid4().hex,
                    lease_expires_at=self._lease(),
                    sources_json="[]",
                    tool_calls=0,
                    model_rounds=0,
                    created_at=timestamp(),
                )
                session.add(turn)
                session.flush()
                session.add(
                    Message(
                        id=uuid.uuid4().hex,
                        conversation_id=conversation_id,
                        turn_id=turn.id,
                        role="user",
                        content=content,
                        created_at=timestamp(),
                    )
                )
                if count == 0 and conversation.title == "Cuộc trò chuyện mới":
                    conversation.title = content[:60]
            else:
                turn.status = "running"
                turn.attempt_token = uuid.uuid4().hex
                turn.lease_expires_at = self._lease()
                turn.error_code = turn.error_message = None
            conversation.updated_at = timestamp()
            history = self._history(session, conversation_id, turn.id)
            history.append({"role": "user", "content": content})
            return Reservation(turn.id, turn.attempt_token, history, conversation.provider)

    def _lease(self):
        return (datetime.now(timezone.utc) + timedelta(seconds=self.lease_seconds)).isoformat()

    def _history(self, session, conversation_id, current_turn_id):
        # Chỉ nạp các cặp hỏi/đáp đã hoàn tất, tối đa 10 lượt và 16000 ký tự.
        turns = session.scalars(
            select(Turn)
            .where(
                Turn.conversation_id == conversation_id,
                Turn.status == "completed",
                Turn.id != current_turn_id,
            )
            .order_by(Turn.created_at.desc())
            .limit(10)
        ).all()
        history = []
        remaining = 16000
        for turn in turns:
            messages = session.scalars(
                select(Message)
                .where(Message.turn_id == turn.id)
                .order_by(Message.created_at, Message.id)
            ).all()
            pair = [{"role": row.role, "content": row.content} for row in messages]
            if sum(len(row["content"]) for row in pair) > remaining:
                continue
            remaining -= sum(len(row["content"]) for row in pair)
            history.insert(0, pair)
        return [message for pair in history for message in pair]

    def complete(self, conversation_id, owner_id, reservation, reply):
        with write_transaction(self.session_factory) as session:
            conversation = owned_conversation(session, conversation_id, owner_id)
            turn = session.get(Turn, reservation.turn_id)
            if (
                turn is None
                or turn.status != "running"
                or turn.attempt_token != reservation.attempt_token
                or conversation.status != "active"
            ):
                raise ConflictError(
                    "stale_attempt",
                    "Lượt xử lý này đã được thay thế. Tải lại hội thoại để xem kết quả mới.",
                )
            turn.status = "completed"
            turn.completed_at = timestamp()
            turn.error_code = turn.error_message = None
            turn.sources_json = json.dumps(reply.sources, ensure_ascii=False)
            turn.tool_calls = reply.tool_calls
            turn.model_rounds = reply.model_rounds
            conversation.updated_at = timestamp()
            session.add(
                Message(
                    id=uuid.uuid4().hex,
                    conversation_id=conversation_id,
                    turn_id=turn.id,
                    role="assistant",
                    content=reply.content,
                    created_at=timestamp(),
                )
            )
            session.flush()
            return self._reply(session, turn, replayed=False)

    def fail(self, reservation, error):
        with write_transaction(self.session_factory) as session:
            turn = session.get(Turn, reservation.turn_id)
            if (
                turn
                and turn.status == "running"
                and turn.attempt_token == reservation.attempt_token
            ):
                turn.status = "failed"
                turn.error_code = error.code
                turn.error_message = error.message
                turn.completed_at = timestamp()

    def _reply(self, session, turn, replayed):
        assistant = session.scalar(
            select(Message).where(Message.turn_id == turn.id, Message.role == "assistant")
        )
        return {
            "turn_id": turn.id,
            "request_id": turn.request_id,
            "replayed": replayed,
            "message": message_data(assistant, turn),
        }
