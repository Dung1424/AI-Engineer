"""Quản lý tài khoản, vai trò RBAC và phiên CSRF trong SQLite."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from document_intake.database import write_transaction
from document_intake.domain.errors import AppError
from document_intake.repositories.models import AuthSession, User


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def user_data(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "workspace_id": user.workspace_id,
        "created_at": user.created_at,
    }


class AuthRepository:
    def __init__(self, session_factory, settings):
        self.session_factory = session_factory
        self.settings = settings

    def _expiry(self, hours=None):
        delta = timedelta(hours=hours if hours is not None else self.settings.session_hours)
        return (datetime.now(timezone.utc) + delta).isoformat()

    def find_by_email(self, email: str):
        normalized = email.strip().lower()
        with self.session_factory() as session:
            return session.scalar(select(User).where(User.email == normalized))

    def list_workspace_users(self, workspace_id: str):
        with self.session_factory() as session:
            rows = session.scalars(
                select(User).where(User.workspace_id == workspace_id).order_by(User.created_at)
            ).all()
            return [user_data(row) for row in rows]

    def create_user(
        self,
        email: str,
        name: str,
        password_hash: str,
        role: str = "admin",
        workspace_id: str = None,
    ):
        normalized = email.strip().lower()
        user_id = uuid.uuid4().hex
        ws_id = workspace_id or uuid.uuid4().hex
        try:
            with write_transaction(self.session_factory) as session:
                user = User(
                    id=user_id,
                    email=normalized,
                    name=name.strip(),
                    password_hash=password_hash,
                    role=role,
                    workspace_id=ws_id,
                    created_at=now_iso(),
                )
                session.add(user)
                session.flush()
                return user_data(user)
        except IntegrityError as exc:
            raise AppError("email_taken", "Email này đã được đăng ký.", 409) from exc

    def ensure_session(self, raw_token: str):
        """Trả về phiên hiện hành hoặc tạo pre-session mới (user_id=None) kèm CSRF token."""
        now = now_iso()
        with write_transaction(self.session_factory) as session:
            session.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
            if raw_token:
                row = session.get(AuthSession, token_hash(raw_token))
                if row is not None and row.expires_at > now:
                    user = session.get(User, row.user_id) if row.user_id else None
                    if row.user_id is None or user is not None:
                        return {
                            "user": user_data(user) if user else None,
                            "csrf_token": row.csrf_token,
                            "new_token": None,
                        }
            fresh = secrets.token_urlsafe(32)
            csrf = secrets.token_urlsafe(32)
            session.add(
                AuthSession(
                    token_hash=token_hash(fresh),
                    user_id=None,
                    csrf_token=csrf,
                    expires_at=self._expiry(hours=1),
                )
            )
            return {"user": None, "csrf_token": csrf, "new_token": fresh}

    def rotate_session(self, old_token: str, user_id: str):
        """Thu hồi phiên cũ và cấp phiên mới kèm CSRF mới khi đăng nhập/đăng xuất."""
        fresh = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(32)
        with write_transaction(self.session_factory) as session:
            if old_token:
                session.execute(
                    delete(AuthSession).where(AuthSession.token_hash == token_hash(old_token))
                )
            session.add(
                AuthSession(
                    token_hash=token_hash(fresh),
                    user_id=user_id,
                    csrf_token=csrf,
                    expires_at=self._expiry(hours=None if user_id else 1),
                )
            )
        return fresh, csrf

    def resolve_session(self, raw_token: str):
        if not raw_token:
            return None, None
        now = now_iso()
        with self.session_factory() as session:
            row = session.get(AuthSession, token_hash(raw_token))
            if row is None or row.expires_at <= now:
                return None, None
            user = session.get(User, row.user_id) if row.user_id else None
            return row.csrf_token, (user_data(user) if user else None)
