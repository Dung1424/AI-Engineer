"""Reserve → gọi model ngoài transaction → finalize; retry giữ nguyên user message."""

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from support_chat.database import write_transaction
from support_chat.domain.dialogue_state import DialogueState
from support_chat.domain.entities import Reservation
from support_chat.domain.errors import ConflictError, ProviderError
from support_chat.repositories.conversations import (
    assert_no_running_turn,
    message_data,
    owned_conversation,
    timestamp,
)
from support_chat.repositories.messages import append_message
from support_chat.repositories.models import Message, Order, Policy, PolicyRevision, Turn
from support_chat.repositories.sessions import validate_actor


class TurnRepository:
    def __init__(self, session_factory, lease_seconds):
        self.session_factory = session_factory
        self.lease_seconds = lease_seconds

    def reserve(self, conversation_id, owner_id, request_id, content, actor=None, action=None):
        material = (
            json.dumps({"content": content, "action": action}, sort_keys=True)
            if action
            else content
        )
        fingerprint = hashlib.sha256(material.encode("utf-8")).hexdigest()
        with write_transaction(self.session_factory) as session:
            if actor is not None:
                validate_actor(session, actor)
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
            if turn and turn.status == "cancelled":
                raise ConflictError(
                    "turn_cancelled",
                    "Lượt bot đã dừng khi chuyển hỗ trợ. Gửi câu mới nếu muốn tiếp tục.",
                )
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
                    action_json=json.dumps(action or {}),
                    tool_calls=0,
                    model_rounds=0,
                    created_at=timestamp(),
                )
                session.add(turn)
                session.flush()
                append_message(
                    session,
                    conversation,
                    "user",
                    content,
                    turn_id=turn.id,
                    author_id=owner_id,
                    client_message_id=request_id,
                )
                if count == 0 and conversation.title == "Cuộc trò chuyện mới":
                    conversation.title = content[:60]
            else:
                turn.status = "running"
                turn.attempt_token = uuid.uuid4().hex
                turn.lease_expires_at = self._lease()
                turn.error_code = turn.error_message = None
            conversation.updated_at = timestamp()
            history = self._history(session, conversation_id, turn.id, conversation.bot_epoch)
            history.append({"role": "user", "content": content})
            return Reservation(
                turn.id,
                turn.attempt_token,
                history,
                conversation.provider,
                bot_epoch=conversation.bot_epoch,
            )

    def _lease(self):
        return (datetime.now(timezone.utc) + timedelta(seconds=self.lease_seconds)).isoformat()

    def _history(self, session, conversation_id, current_turn_id, bot_epoch=0):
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
            # Trạng thái do backend lưu, chỉ tái dùng trong cùng chế độ bot.
            trace = json.loads(turn.trace_json or "{}")
            if trace.get("bot_epoch", 0) != bot_epoch:
                continue
            state = self._dialogue_state(turn)
            for row in pair:
                if row["role"] == "assistant":
                    row["dialogue_state"] = state.model_dump()
            if sum(len(row["content"]) for row in pair) > remaining:
                continue
            remaining -= sum(len(row["content"]) for row in pair)
            history.insert(0, pair)
        if not history and turns:
            # Chỉ giữ con trỏ đã xác minh qua bàn giao; không nạp lại yêu cầu/tác vụ cũ.
            carry = self._dialogue_state(turns[0])
            if carry.order_code:
                carry.awaiting_order = False
                carry.order_choices = []
                carry.requires_order_confirmation = True
                carry.awaiting_order_confirmation = False
                history.append(
                    [
                        {
                            "role": "assistant",
                            "content": "Tham chiếu đơn được giữ để khách xác nhận lại.",
                            "dialogue_state": carry.model_dump(),
                        }
                    ]
                )
        return [message for pair in history for message in pair]

    @staticmethod
    def _dialogue_state(turn):
        try:
            plan = json.loads(turn.reply_plan_json or "{}")
            state = DialogueState.model_validate(plan.get("dialogue_state") or {})
            if state.order_reference_at is None and (state.order_code or state.awaiting_order):
                state.order_reference_at = datetime.fromisoformat(turn.completed_at).timestamp()
            return state
        except (ValueError, TypeError, AttributeError):
            return DialogueState()

    def complete(self, conversation_id, owner_id, reservation, reply, actor=None):
        with write_transaction(self.session_factory) as session:
            if actor is not None:
                validate_actor(session, actor)
            conversation = owned_conversation(session, conversation_id, owner_id)
            turn = session.get(Turn, reservation.turn_id)
            if (
                turn is None
                or turn.status != "running"
                or turn.attempt_token != reservation.attempt_token
                or conversation.status != "active"
                or conversation.bot_epoch != reservation.bot_epoch
            ):
                raise ConflictError(
                    "stale_attempt",
                    "Lượt xử lý này đã được thay thế. Tải lại hội thoại để xem kết quả mới.",
                )
            if actor is not None:
                for source in reply.sources:
                    if source.get("type") == "order" and source.get("found"):
                        order = session.get(Order, source.get("order_code"))
                        if order is None or order.customer_id != actor.user_id:
                            raise ProviderError(
                                "source_access_changed",
                                "Quyền xem dữ liệu đã thay đổi. Vui lòng tra lại.",
                            )
            for source in reply.sources:
                if source.get("type") == "policy":
                    for item in source.get("items", []):
                        if item.get("revision_id"):
                            policy = session.get(Policy, item["id"])
                            published = (
                                session.scalar(
                                    select(PolicyRevision.id).where(
                                        PolicyRevision.policy_code == item["id"],
                                        PolicyRevision.number == policy.published_revision,
                                    )
                                )
                                if policy
                                else None
                            )
                            if published != item["revision_id"]:
                                raise ProviderError(
                                    "source_changed",
                                    "Chính sách vừa được cập nhật. Bạn thử lại để nhận thông tin mới nhất nhé.",
                                )
            turn.reply_plan_json = json.dumps(reply.reply_plan, ensure_ascii=False)
            turn.trace_json = json.dumps(
                {**reply.trace, "bot_epoch": conversation.bot_epoch}, ensure_ascii=False
            )
            turn.status = "completed"
            turn.completed_at = timestamp()
            turn.error_code = turn.error_message = None
            turn.sources_json = json.dumps(reply.sources, ensure_ascii=False)
            turn.tool_calls = reply.tool_calls
            turn.model_rounds = reply.model_rounds
            conversation.updated_at = timestamp()
            append_message(session, conversation, "assistant", reply.content, turn_id=turn.id)
            session.flush()
            return self._reply(session, turn, replayed=False)

    def fail(self, reservation, error):
        with write_transaction(self.session_factory) as session:
            turn = session.get(Turn, reservation.turn_id)
            if (
                turn
                and turn.status == "cancelled"
                and turn.attempt_token == reservation.attempt_token
                and hasattr(error, "trace")
            ):
                turn.trace_json = json.dumps(
                    {**error.trace, "error_code": "turn_cancelled"}, ensure_ascii=False
                )
            if (
                turn
                and turn.status == "running"
                and turn.attempt_token == reservation.attempt_token
            ):
                turn.status = "failed"
                turn.trace_json = json.dumps(
                    getattr(error, "trace", {"error_code": error.code}), ensure_ascii=False
                )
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
