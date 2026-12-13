"""Danh tính do backend xác thực; không nhận quyền từ body hoặc model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ActorContext:
    user_id: str
    role: str
    session_hash: str
    request_id: str = ""

    @property
    def owner_id(self):
        return self.user_id
