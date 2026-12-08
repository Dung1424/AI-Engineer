"""Điều phối lượt chat; provider không biết cách commit hội thoại."""

import logging

from support_chat.domain.errors import AppError, ProviderError

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(self, turn_repository, providers):
        self.turn_repository = turn_repository
        self.providers = providers

    def send(self, conversation_id, owner_id, request_id, content):
        reservation = self.turn_repository.reserve(conversation_id, owner_id, request_id, content)
        if reservation.completed_reply is not None:
            return reservation.completed_reply
        try:
            reply = self.providers[reservation.provider].reply(reservation.history)
            return self.turn_repository.complete(conversation_id, owner_id, reservation, reply)
        except AppError as exc:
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
