"""Xác thực tài khoản, CSRF constant-time, giới hạn thử mật khẩu và kiểm tra RBAC."""

import secrets
import time
from collections import OrderedDict
from threading import Lock

from document_intake.domain.errors import AppError
from document_intake.services.passwords import DUMMY_HASH, hash_password, verify_password

COOKIE_NAME = "intake_auth_session"


class RateLimiter:
    def __init__(self):
        self._entries = OrderedDict()
        self._lock = Lock()

    def check(self, key, limit=20, window=60):
        now = time.monotonic()
        with self._lock:
            while self._entries and next(iter(self._entries.values()))[0] <= now:
                self._entries.popitem(last=False)
            expiry, count = self._entries.get(key, (now + window, 0))
            if count >= limit or (key not in self._entries and len(self._entries) >= 10000):
                raise AppError("rate_limited", "Quá nhiều yêu cầu. Chờ một phút rồi thử lại.", 429)
            self._entries[key] = (expiry, count + 1)


class AuthService:
    def __init__(self, repository, settings):
        self.repository = repository
        self.settings = settings
        self.limiter = RateLimiter()

    def me(self, raw_token: str):
        return self.repository.ensure_session(raw_token)

    def validate_write(self, request):
        token = request.cookies.get(COOKIE_NAME, "")
        supplied = request.headers.get("X-CSRF-Token", "")
        expected, _ = self.repository.resolve_session(token)
        if not expected or not supplied or not secrets.compare_digest(expected, supplied):
            raise AppError(
                "csrf_invalid",
                "Phiên bảo vệ đã thay đổi hoặc hết hạn. Tải lại trang rồi thử lại.",
                403,
            )

    def current_actor(self, request):
        token = request.cookies.get(COOKIE_NAME, "")
        _, user = self.repository.resolve_session(token)
        if user is None:
            raise AppError("unauthenticated", "Vui lòng đăng nhập để tiếp tục.", 401)
        return user

    def register(self, raw_token: str, email: str, name: str, password: str, address: str):
        self.limiter.check(("register", address), limit=10, window=60)
        user = self.repository.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role="admin",
        )
        new_token, csrf = self.repository.rotate_session(raw_token, user["id"])
        return user, new_token, csrf

    def login(self, raw_token: str, email: str, password: str, address: str):
        normalized = email.strip().lower()
        self.limiter.check(("login_ip", address), limit=20, window=60)
        self.limiter.check(("login_email", normalized), limit=10, window=60)
        user = self.repository.find_by_email(normalized)
        encoded = user.password_hash if user else DUMMY_HASH
        ok = verify_password(encoded, password)
        if not ok or user is None:
            raise AppError("invalid_credentials", "Email hoặc mật khẩu chưa đúng.", 401)
        new_token, csrf = self.repository.rotate_session(raw_token, user.id)
        return (
            {
                "id": user.id,
                "email": user.email,
                "name": user.name,
                "role": user.role,
                "workspace_id": user.workspace_id,
                "created_at": user.created_at,
            },
            new_token,
            csrf,
        )

    def logout(self, raw_token: str):
        return self.repository.rotate_session(raw_token, None)

    def create_team_member(self, actor: dict, email: str, name: str, password: str, role: str):
        if actor["role"] != "admin":
            raise AppError("forbidden", "Chỉ quản trị viên mới được tạo thành viên trong kho.", 403)
        return self.repository.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role=role,
            workspace_id=actor["workspace_id"],
        )

    def list_team_members(self, actor: dict):
        if actor["role"] != "admin":
            raise AppError("forbidden", "Chỉ quản trị viên mới xem được danh sách thành viên.", 403)
        return self.repository.list_workspace_users(actor["workspace_id"])
