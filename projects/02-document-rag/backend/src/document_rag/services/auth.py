"""Xác thực, CSRF và hạn chế thử đăng nhập trong một process."""

import hashlib
import secrets
import time
from collections import OrderedDict
from threading import Lock

from document_rag.domain.errors import AppError
from document_rag.repositories.auth import COOKIE_NAME
from document_rag.services.passwords import DUMMY_HASH, hash_password, verify_password


class AuthService:
    def __init__(self, repository):
        self.repository = repository
        self.attempts, self.lock = OrderedDict(), Lock()

    def limit(self, identity):
        key = hashlib.sha256(identity.encode()).hexdigest()
        now = time.monotonic()
        with self.lock:
            while self.attempts and (
                len(self.attempts) >= 4096 or next(iter(self.attempts.values()))[0] <= now - 900
            ):
                self.attempts.popitem(last=False)
            started, count = self.attempts.get(key, (now, 0))
            if count >= 12:
                raise AppError(
                    "auth_rate_limited", "Đã thử quá nhiều lần. Hãy chờ 15 phút rồi thử lại.", 429
                )
            self.attempts[key] = (started, count + 1)

    def identity(self, request, required=True):
        value = self.repository.resolve(request.cookies.get(COOKIE_NAME, ""))
        if required and (not value or not value["user"]):
            raise AppError("authentication_required", "Bạn cần đăng nhập để mở kho tài liệu.", 401)
        return value

    def validate_write(self, request):
        value = self.identity(request, required=False)
        supplied = request.headers.get("x-csrf-token", "")
        if not value or not secrets.compare_digest(supplied, value["csrf_token"]):
            raise AppError(
                "csrf_invalid", "Phiên bảo mật đã thay đổi. Tải lại trang rồi thử lại.", 403
            )

    def login(self, email, password, peer):
        self.limit("login:" + peer)
        self.limit("email:" + email)
        user = self.repository.find_user(email)
        valid = verify_password(user["password_hash"] if user else DUMMY_HASH, password)
        if not user or not valid:
            raise AppError("invalid_credentials", "Email hoặc mật khẩu chưa đúng.", 401)
        return user["id"]

    def register(self, email, name, password, peer):
        self.limit("register:" + peer)
        encoded = hash_password(password)
        return self.repository.register(email, name, encoded)

    def guard(self, request):
        from document_rag.repositories.auth import token_hash
        from document_rag.repositories.library import timestamp
        from document_rag.repositories.models import AuthSession

        digest = token_hash(request.cookies.get(COOKIE_NAME, ""))

        def validate(session):
            row = session.get(AuthSession, digest)
            if row is None or row.user_id is None or row.expires_at <= timestamp():
                raise AppError(
                    "authentication_required", "Phiên đã kết thúc. Đăng nhập và hỏi lại.", 401
                )

        return validate
