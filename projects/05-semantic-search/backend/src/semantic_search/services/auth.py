"""Dịch vụ xác thực, rate limit đăng nhập và quản lý phân quyền RBAC 3 vai trò (admin/editor/viewer)."""

import secrets
import time
from collections import defaultdict, deque

from semantic_search.domain.errors import AppError
from semantic_search.services.passwords import DUMMY_HASH, hash_password, verify_password

VALID_ROLES = {"admin", "editor", "viewer"}


class _RateLimiter:
    def __init__(self, limit: int = 12, window_seconds: int = 60):
        self.limit = limit
        self.window = window_seconds
        self.hits = defaultdict(deque)

    def check(self, key: str):
        now = time.monotonic()
        bucket = self.hits[key]
        while bucket and now - bucket[0] > self.window:
            bucket.popleft()
        if len(bucket) >= self.limit:
            raise AppError(
                "rate_limited",
                "Quá nhiều lượt thử trong một phút. Vui lòng đợi chút rồi thử lại.",
                429,
            )
        bucket.append(now)


class AuthService:
    def __init__(self, repository, settings):
        self.repository = repository
        self.settings = settings
        self.limiter = _RateLimiter(limit=15, window_seconds=60)

    def ensure_session(self, raw_token: str) -> tuple:
        existing = self.repository.get_session(raw_token)
        if existing is not None:
            return existing, None
        created = self.repository.create_session(user_id=None)
        return {
            "csrf_token": created["csrf_token"],
            "user": None,
        }, created["raw_token"]

    def verify_csrf(self, session_data: dict, header_token: str):
        expected = (session_data or {}).get("csrf_token") or ""
        provided = (header_token or "").strip()
        if not expected or not provided or not secrets.compare_digest(expected, provided):
            raise AppError("csrf_invalid", "Mã CSRF không hợp lệ hoặc phiên đã hết hạn.", 403)

    def register(self, email: str, name: str, password: str, old_token: str = "") -> tuple:
        self.limiter.check(f"reg:{email.strip().lower()}")
        if len(password) < 8:
            raise AppError("weak_password", "Mật khẩu cần tối thiểu 8 ký tự.", 422)
        user = self.repository.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role="admin",
        )
        if old_token:
            self.repository.delete_session(old_token)
        created = self.repository.create_session(user_id=user["id"])
        return {"user": user, "csrf_token": created["csrf_token"]}, created["raw_token"]

    def login(self, email: str, password: str, old_token: str = "") -> tuple:
        key = email.strip().lower()
        self.limiter.check(f"login:{key}")
        user = self.repository.find_by_email(key)
        if user is None:
            verify_password(DUMMY_HASH, password)
            raise AppError("invalid_credentials", "Email hoặc mật khẩu chưa đúng.", 401)
        if not verify_password(user.password_hash, password):
            raise AppError("invalid_credentials", "Email hoặc mật khẩu chưa đúng.", 401)
        if old_token:
            self.repository.delete_session(old_token)
        created = self.repository.create_session(user_id=user.id)
        return (
            {
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "name": user.name,
                    "role": user.role,
                    "workspace_id": user.workspace_id,
                    "created_at": user.created_at,
                },
                "csrf_token": created["csrf_token"],
            },
            created["raw_token"],
        )

    def logout(self, raw_token: str) -> tuple:
        if raw_token:
            self.repository.delete_session(raw_token)
        created = self.repository.create_session(user_id=None)
        return {"user": None, "csrf_token": created["csrf_token"]}, created["raw_token"]

    def create_member(self, actor: dict, email: str, name: str, password: str, role: str) -> dict:
        if actor["role"] != "admin":
            raise AppError("forbidden", "Chỉ quản trị viên mới được thêm thành viên.", 403)
        if role not in VALID_ROLES:
            raise AppError("invalid_role", "Vai trò chỉ nhận admin, editor hoặc viewer.", 422)
        if len(password) < 8:
            raise AppError("weak_password", "Mật khẩu cần tối thiểu 8 ký tự.", 422)
        return self.repository.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role=role,
            workspace_id=actor["workspace_id"],
        )

    def list_members(self, actor: dict) -> list:
        if actor["role"] != "admin":
            raise AppError("forbidden", "Chỉ quản trị viên mới được xem danh sách nhóm.", 403)
        return self.repository.list_workspace_users(actor["workspace_id"])
