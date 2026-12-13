"""Tài khoản local; tạo/đổi mật khẩu và thu hồi phiên trong transaction ngắn."""

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from support_chat.database import write_transaction
from support_chat.domain.errors import AppError
from support_chat.repositories.models import SessionRecord, User
from support_chat.repositories.sessions import timestamp, valid_session


def user_data(user):
    return {"id": user.id, "email": user.email_normalized, "role": user.role}


class UserRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def find(self, email):
        with self.session_factory() as session:
            return session.scalar(select(User).where(User.email_normalized == email))

    def create(self, email, password_hash, role="customer", preauth_digest=None):
        try:
            with write_transaction(self.session_factory) as session:
                if preauth_digest and valid_session(session, preauth_digest).phase != "preauth":
                    raise AppError(
                        "authentication_required", "Phiên đăng ký không còn hợp lệ.", 401
                    )
                user = User(
                    id=uuid.uuid4().hex,
                    email_normalized=email,
                    password_hash=password_hash,
                    role=role,
                    status="active",
                    created_at=timestamp(),
                )
                session.add(user)
                session.flush()
                return user_data(user)
        except IntegrityError as exc:
            raise AppError(
                "registration_unavailable", "Chưa thể tạo tài khoản với thông tin này.", 409
            ) from exc

    def reset_password(self, email, encoded):
        with write_transaction(self.session_factory) as session:
            user = session.scalar(select(User).where(User.email_normalized == email))
            if user is None:
                raise AppError("user_not_found", "Không tìm thấy tài khoản.", 404)
            user.password_hash = encoded
            session.execute(
                update(SessionRecord)
                .where(SessionRecord.user_id == user.id)
                .values(revoked_at=timestamp())
            )

    def disable(self, email):
        with write_transaction(self.session_factory) as session:
            user = session.scalar(select(User).where(User.email_normalized == email))
            if user is None:
                raise AppError("user_not_found", "Không tìm thấy tài khoản.", 404)
            admins = session.scalar(
                select(func.count())
                .select_from(User)
                .where(User.role == "admin", User.status == "active")
            )
            if user.role == "admin" and user.status == "active" and admins <= 1:
                raise AppError("last_admin", "Không thể vô hiệu hóa quản trị viên cuối cùng.", 409)
            user.status = "disabled"
            session.execute(
                update(SessionRecord)
                .where(SessionRecord.user_id == user.id)
                .values(revoked_at=timestamp())
            )
