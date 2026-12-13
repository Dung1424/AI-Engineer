"""Đăng nhập bằng pre-session/CSRF, xoay cookie và giới hạn thử trong một process."""

import secrets
import time
from collections import OrderedDict
from threading import Lock

from sqlalchemy import delete

from support_chat.database import write_transaction
from support_chat.domain.errors import AppError, AuthenticationError
from support_chat.repositories.models import SessionRecord, User
from support_chat.repositories.sessions import (
    SessionRepository,
    expires_after,
    timestamp,
    token_hash,
    valid_session,
)
from support_chat.repositories.users import UserRepository, user_data
from support_chat.services.passwords import DUMMY_HASH, HASHER, hash_password, verify_password


class RateLimiter:
    def __init__(self):
        self.entries = OrderedDict()
        self.lock = Lock()

    def check(self, key, limit, window=60):
        now = time.monotonic()
        with self.lock:
            while self.entries and next(iter(self.entries.values()))[0] <= now:
                self.entries.popitem(last=False)
            expiry, count = self.entries.get(key, (now + window, 0))
            if count >= limit or (key not in self.entries and len(self.entries) >= 10000):
                raise AppError("rate_limited", "Quá nhiều yêu cầu. Chờ một phút rồi thử lại.", 429)
            self.entries[key] = (expiry, count + 1)


class AuthService:
    def __init__(self, session_factory, settings):
        self.session_factory = session_factory
        self.settings = settings
        self.sessions = SessionRepository(session_factory)
        self.users = UserRepository(session_factory)
        self.limiter = RateLimiter()

    def authenticate(self, token, request_id=""):
        return self.sessions.authenticate(token, request_id)

    def csrf(self, token, supplied):
        with self.session_factory() as session:
            row = valid_session(session, token_hash(token))
            if not isinstance(supplied, str) or not secrets.compare_digest(
                row.csrf_token, supplied
            ):
                raise AppError(
                    "csrf_invalid", "Phiên bảo vệ đã thay đổi. Tải lại trang rồi thử lại.", 403
                )
            if row.phase == "authenticated":
                user = session.get(User, row.user_id)
                if user is None or user.status != "active":
                    raise AuthenticationError()

    def bootstrap(self, token, address):
        self.limiter.check(("bootstrap", address), self.settings.auth_bootstrap_limit)
        with write_transaction(self.session_factory) as session:
            session.execute(
                delete(SessionRecord).where(
                    (SessionRecord.expires_at <= timestamp())
                    | SessionRecord.revoked_at.is_not(None)
                )
            )
            digest = token_hash(token)
            row = session.get(SessionRecord, digest) if digest else None
            if row and row.phase == "authenticated":
                user = session.get(User, row.user_id)
                if user is None or user.status != "active":
                    row = None
            if row:
                return row.csrf_token, None
            raw = secrets.token_urlsafe(32)
            row = SessionRecord(
                token_hash=token_hash(raw),
                phase="preauth",
                user_id=None,
                csrf_token=secrets.token_urlsafe(32),
                created_at=timestamp(),
                expires_at=expires_after(self.settings.preauth_seconds),
            )
            session.add(row)
            return row.csrf_token, raw

    def require_preauth(self, token):
        with self.session_factory() as session:
            row = valid_session(session, token_hash(token))
            if row.phase != "preauth":
                raise AppError("already_authenticated", "Đăng xuất trước khi đổi tài khoản.", 409)

    def register(self, token, email, password, address):
        self.limiter.check(("register", address), self.settings.auth_register_limit)
        self.require_preauth(token)
        return self.users.create(email, hash_password(password), "customer", token_hash(token))

    def login(self, token, csrf, email, password, address):
        self.limiter.check(("login_ip", address), self.settings.auth_login_limit)
        self.limiter.check(("login_account", email), self.settings.auth_login_limit)
        self.require_preauth(token)
        user = self.users.find(email)
        encoded = user.password_hash if user else DUMMY_HASH
        verified = verify_password(encoded, password)
        if not verified or user is None or user.status != "active":
            raise AppError("invalid_credentials", "Email hoặc mật khẩu chưa đúng.", 401)
        rehashed = hash_password(password) if HASHER.check_needs_rehash(encoded) else encoded
        with write_transaction(self.session_factory) as session:
            previous = valid_session(session, token_hash(token))
            current = session.get(User, user.id)
            if (
                previous.phase != "preauth"
                or not secrets.compare_digest(previous.csrf_token, csrf)
                or current is None
                or current.status != "active"
                or current.password_hash != encoded
            ):
                raise AuthenticationError()
            previous.revoked_at = timestamp()
            current.password_hash = rehashed
            raw, new_csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            session.add(
                SessionRecord(
                    token_hash=token_hash(raw),
                    phase="authenticated",
                    user_id=current.id,
                    csrf_token=new_csrf,
                    created_at=timestamp(),
                    expires_at=expires_after(self.settings.session_seconds),
                )
            )
            return user_data(current), raw, new_csrf

    def logout(self, actor):
        with write_transaction(self.session_factory) as session:
            row = valid_session(session, actor.session_hash)
            row.revoked_at = timestamp()

    def me(self, actor):
        with self.session_factory() as session:
            from support_chat.repositories.sessions import validate_actor

            return user_data(validate_actor(session, actor))
