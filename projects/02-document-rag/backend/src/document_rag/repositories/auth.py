"""Lưu tài khoản và phiên; token cookie chỉ lưu dạng SHA-256."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from document_rag.database import write_transaction
from document_rag.domain.errors import AppError
from document_rag.repositories.library import timestamp
from document_rag.repositories.models import AuthSession, User, Workspace

COOKIE_NAME = "rag_auth_session"


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def public_user(user):
    return {"id": user.id, "email": user.email, "name": user.name}


class AuthRepository:
    def __init__(self, session_factory, settings):
        self.session_factory, self.settings = session_factory, settings

    def resolve(self, token):
        if not token or len(token) != 43:
            return None
        with self.session_factory() as session:
            row = session.get(AuthSession, token_hash(token))
            if row is None or row.expires_at <= timestamp():
                return None
            user = session.get(User, row.user_id) if row.user_id else None
            return {
                "user": public_user(user) if user else None,
                "workspace_id": user.workspace_id if user else None,
                "csrf_token": row.csrf_token,
                "token_hash": row.token_hash,
            }

    def rotate(self, old_token, user_id=None):
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        hours = self.settings.session_hours if user_id else 1
        expires = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()
        with write_transaction(self.session_factory) as session:
            session.execute(delete(AuthSession).where(AuthSession.expires_at <= timestamp()))
            if old_token:
                session.execute(
                    delete(AuthSession).where(AuthSession.token_hash == token_hash(old_token))
                )
            session.add(
                AuthSession(
                    token_hash=token_hash(token),
                    user_id=user_id,
                    csrf_token=csrf,
                    expires_at=expires,
                )
            )
        return token, self.resolve(token)

    def find_user(self, email):
        with self.session_factory() as session:
            row = session.scalar(select(User).where(User.email == email))
            return {"id": row.id, "password_hash": row.password_hash} if row else None

    def register(self, email, name, password_hash):
        user_id, workspace_id = uuid.uuid4().hex, secrets.token_hex(32)
        try:
            with write_transaction(self.session_factory) as session:
                session.add(Workspace(id=workspace_id, corpus_revision=0))
                session.flush()
                session.add(
                    User(
                        id=user_id,
                        email=email,
                        name=name,
                        password_hash=password_hash,
                        workspace_id=workspace_id,
                    )
                )
        except IntegrityError as exc:
            raise AppError(
                "registration_conflict",
                "Không tạo được tài khoản với email này. Hãy đăng nhập hoặc dùng email khác.",
                409,
            ) from exc
        return user_id
