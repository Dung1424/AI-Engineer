"""Điều phối lượt chat; provider không biết cách commit hội thoại."""

import logging

from support_chat.domain.errors import AppError, ProviderError
from support_chat.providers.base import ChatProvider

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(
        self,
        turn_repository,
        providers: dict[str, ChatProvider],
        action_provider=None,
        support_repository=None,
    ):
        self.turn_repository = turn_repository
        self.providers = providers
        self.action_provider = action_provider
        self.support_repository = support_repository

    def send(self, conversation_id, owner_id, request_id, content, actor=None, action=None):
        if self.support_repository is not None and actor is not None and not action:
            result = self.support_repository.customer_message(
                conversation_id, owner_id, content, request_id, actor
            )
            if result is not None:
                return result
        reservation = self.turn_repository.reserve(
            conversation_id,
            owner_id,
            request_id,
            content,
            actor=actor,
            **({"action": action} if action else {}),
        )
        if reservation.completed_reply is not None:
            return reservation.completed_reply
        reply = None
        try:
            if action:
                if self.action_provider is None:
                    raise ProviderError("action_unavailable", "Chưa hỗ trợ thao tác có cấu trúc.")
                reply = self.action_provider.reply(reservation.history, actor=actor, action=action)
            else:
                reply = self.providers[reservation.provider].reply(reservation.history, actor=actor)
            return self.turn_repository.complete(
                conversation_id, owner_id, reservation, reply, actor=actor
            )
        except AppError as exc:
            if reply is not None and not hasattr(exc, "trace"):
                exc.trace = {**reply.trace, "error_code": exc.code}
            self.turn_repository.fail(reservation, exc)
            raise
        except Exception as exc:
            # Không để nội dung prompt/provider exception lọt vào response hoặc log.
            logger.error("chat_failed type=%s turn_id=%s", type(exc).__name__, reservation.turn_id)
            error = ProviderError(
                "internal_error", "Lượt trả lời gặp lỗi. Tin nhắn vẫn được lưu để bạn thử lại."
            )
            self.turn_repository.fail(reservation, error)
            raise error from exc
