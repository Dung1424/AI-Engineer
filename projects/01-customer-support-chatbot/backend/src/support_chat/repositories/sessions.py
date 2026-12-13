"""Phiên lưu hash, kiểm trạng thái mới nhất trong transaction của thao tác dữ liệu."""

import hashlib
import re
from datetime import datetime, timedelta, timezone

from support_chat.domain.actors import ActorContext
from support_chat.domain.errors import AuthenticationError
from support_chat.repositories.models import SessionRecord, User

COOKIE_NAME = "support_session"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def expires_after(seconds):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()


def token_hash(token):
    if not isinstance(token, str) or re.fullmatch(r"[A-Za-z0-9_-]{43}", token) is None:
        return None
    return hashlib.sha256(token.encode()).hexdigest()


def valid_session(session, digest):
    row = session.get(SessionRecord, digest) if digest else None
    if row is None or row.revoked_at or row.expires_at <= timestamp():
        raise AuthenticationError()
    return row


def validate_actor(session, actor):
    if actor is None:
        raise AuthenticationError()
    row = valid_session(session, actor.session_hash)
    user = session.get(User, row.user_id) if row.phase == "authenticated" else None
    if (
        user is None
        or user.status != "active"
        or user.id != actor.user_id
        or user.role != actor.role
    ):
        raise AuthenticationError()
    return user


class SessionRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def authenticate(self, token, request_id=""):
        digest = token_hash(token)
        with self.session_factory() as session:
            row = valid_session(session, digest)
            user = session.get(User, row.user_id) if row.phase == "authenticated" else None
            if user is None or user.status != "active":
                raise AuthenticationError()
            return ActorContext(user.id, user.role, digest, request_id)
