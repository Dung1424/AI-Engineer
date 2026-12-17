"""Kho lưu trữ tài khoản RBAC (admin/editor/viewer) và phiên cookie hash + CSRF."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import delete, select

from semantic_search.database import write_transaction
from semantic_search.domain.errors import AppError
from semantic_search.repositories.models import AuthSession, User


def _now():
    return datetime.now(timezone.utc)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()


def public_user(user: User) -> dict:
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

    def find_by_email(self, email: str) -> Optional[User]:
        normalized = email.strip().lower()
        with self.session_factory() as session:
            return session.scalar(select(User).where(User.email == normalized))

    def create_user(
        self,
        email: str,
        name: str,
        password_hash: str,
        role: str = "admin",
        workspace_id: Optional[str] = None,
    ) -> dict:
        normalized = email.strip().lower()
        with write_transaction(self.session_factory) as session:
            existing = session.scalar(select(User).where(User.email == normalized))
            if existing is not None:
                raise AppError("email_exists", "Email này đã được đăng ký.", 409)
            user = User(
                id=uuid.uuid4().hex,
                email=normalized,
                name=name.strip()[:80],
                password_hash=password_hash,
                role=role,
                workspace_id=workspace_id or uuid.uuid4().hex,
                created_at=_now().isoformat(),
            )
            session.add(user)
            session.flush()
            return public_user(user)

    def list_workspace_users(self, workspace_id: str) -> list:
        with self.session_factory() as session:
            users = session.scalars(
                select(User)
                .where(User.workspace_id == workspace_id)
                .order_by(User.created_at.asc())
            ).all()
            return [public_user(item) for item in users]

    def create_session(self, user_id: Optional[str] = None) -> dict:
        raw_token = secrets.token_urlsafe(32)
        csrf_token = secrets.token_urlsafe(24)
        expires_at = (_now() + timedelta(hours=self.settings.session_hours)).isoformat()
        with write_transaction(self.session_factory) as session:
            session.execute(delete(AuthSession).where(AuthSession.expires_at < _now().isoformat()))
            session.add(
                AuthSession(
                    token_hash=hash_token(raw_token),
                    user_id=user_id,
                    csrf_token=csrf_token,
                    expires_at=expires_at,
                )
            )
        return {"raw_token": raw_token, "csrf_token": csrf_token, "expires_at": expires_at}

    def get_session(self, raw_token: str) -> Optional[dict]:
        if not raw_token:
            return None
        digest = hash_token(raw_token)
        with self.session_factory() as session:
            record = session.get(AuthSession, digest)
            if record is None or record.expires_at < _now().isoformat():
                return None
            user = session.get(User, record.user_id) if record.user_id else None
            return {
                "token_hash": record.token_hash,
                "csrf_token": record.csrf_token,
                "user": public_user(user) if user else None,
            }

    def delete_session(self, raw_token: str):
        if not raw_token:
            return
        with write_transaction(self.session_factory) as session:
            session.execute(
                delete(AuthSession).where(AuthSession.token_hash == hash_token(raw_token))
            )
