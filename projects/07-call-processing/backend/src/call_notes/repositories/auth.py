"""Lưu trữ tài khoản RBAC 3 vai trò (admin/reviewer/agent) và phiên cookie hash cho Mây Notes."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select

from call_notes.database import write_transaction
from call_notes.domain.errors import AppError
from call_notes.repositories.models import AuthSession, User

VALID_ROLES = ("admin", "reviewer", "agent")


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _user_dict(user: User) -> dict:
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

    def count_users(self) -> int:
        with self.session_factory() as session:
            return int(session.scalar(select(func.count()).select_from(User)) or 0)

    def find_by_email(self, email: str):
        normalized = email.strip().lower()
        with self.session_factory() as session:
            return session.scalar(select(User).where(User.email == normalized))

    def list_workspace_users(self, workspace_id: str) -> list:
        with self.session_factory() as session:
            rows = session.scalars(
                select(User)
                .where(User.workspace_id == workspace_id)
                .order_by(User.created_at.asc())
            ).all()
            return [_user_dict(u) for u in rows]

    def create_user(
        self,
        email: str,
        name: str,
        password_hash: str,
        role: str = "agent",
        workspace_id=None,
    ) -> dict:
        normalized = email.strip().lower()
        if role not in VALID_ROLES:
            raise AppError("invalid_role", "Vai trò không hợp lệ (admin, reviewer, agent).", 422)
        with write_transaction(self.session_factory) as session:
            existing = session.scalar(select(User).where(User.email == normalized))
            if existing is not None:
                raise AppError("email_exists", "Email này đã được đăng ký.", 409)
            user = User(
                id=uuid.uuid4().hex,
                email=normalized,
                name=name.strip(),
                password_hash=password_hash,
                role=role,
                workspace_id=workspace_id or uuid.uuid4().hex,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            session.add(user)
            session.flush()
            return _user_dict(user)

    def create_session(self, user_id: str) -> tuple:
        raw_token = secrets.token_urlsafe(32)
        csrf_token = secrets.token_hex(24)
        now = datetime.now(timezone.utc)
        expires = now + timedelta(hours=self.settings.session_hours)
        with write_transaction(self.session_factory) as session:
            session.add(
                AuthSession(
                    token_hash=_token_hash(raw_token),
                    user_id=user_id,
                    csrf_token=csrf_token,
                    expires_at=expires.isoformat(),
                    created_at=now.isoformat(),
                )
            )
        return raw_token, csrf_token

    def resolve_session(self, raw_token: str):
        if not raw_token:
            return None
        digest = _token_hash(raw_token)
        with self.session_factory() as session:
            row = session.get(AuthSession, digest)
            if row is None:
                return None
            if datetime.fromisoformat(row.expires_at) <= datetime.now(timezone.utc):
                return None
            user = session.get(User, row.user_id)
            if user is None:
                return None
            return {**_user_dict(user), "csrf_token": row.csrf_token}

    def delete_session(self, raw_token: str):
        if not raw_token:
            return
        digest = _token_hash(raw_token)
        with write_transaction(self.session_factory) as session:
            session.execute(delete(AuthSession).where(AuthSession.token_hash == digest))
