"""Giới hạn không xếp hàng: mỗi khách một lượt AI và tổng số lượt trong process."""

from contextlib import contextmanager
from threading import Lock

from support_chat.domain.errors import ProviderError


class InferenceLimiter:
    def __init__(self, capacity=2):
        self.capacity = capacity
        self.active = set()
        self.lock = Lock()

    @contextmanager
    def acquire(self, user_id):
        with self.lock:
            if user_id in self.active or len(self.active) >= self.capacity:
                raise ProviderError(
                    "model_busy",
                    "Trợ lý đang bận xử lý. Bạn chờ một chút rồi thử lại cùng yêu cầu nhé.",
                )
            self.active.add(user_id)
        try:
            yield
        finally:
            with self.lock:
                self.active.discard(user_id)
