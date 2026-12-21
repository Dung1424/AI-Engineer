"""Dịch vụ xác thực Argon2id và quản lý thành viên trong cùng kho cuộc gọi."""

from call_notes.domain.errors import AppError
from call_notes.services.passwords import hash_password, verify_password


class AuthService:
    def __init__(self, repository):
        self.repository = repository

    def register(self, email: str, name: str, password: str) -> tuple:
        if len(password) < 8:
            raise AppError("weak_password", "Mật khẩu cần tối thiểu 8 ký tự.", 422)
        user = self.repository.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role="admin",
        )
        raw_token, csrf_token = self.repository.create_session(user["id"])
        return user, raw_token, csrf_token

    def login(self, email: str, password: str) -> tuple:
        user_row = self.repository.find_by_email(email)
        if user_row is None or not verify_password(user_row.password_hash, password):
            raise AppError("invalid_credentials", "Email hoặc mật khẩu không đúng.", 401)
        raw_token, csrf_token = self.repository.create_session(user_row.id)
        user = {
            "id": user_row.id,
            "email": user_row.email,
            "name": user_row.name,
            "role": user_row.role,
            "workspace_id": user_row.workspace_id,
            "created_at": user_row.created_at,
        }
        return user, raw_token, csrf_token

    def resolve(self, raw_token: str):
        return self.repository.resolve_session(raw_token)

    def logout(self, raw_token: str):
        self.repository.delete_session(raw_token)

    def list_users(self, workspace_id: str) -> list:
        return self.repository.list_workspace_users(workspace_id)

    def create_member(
        self, workspace_id: str, email: str, name: str, password: str, role: str
    ) -> dict:
        if len(password) < 8:
            raise AppError("weak_password", "Mật khẩu cần tối thiểu 8 ký tự.", 422)
        return self.repository.create_user(
            email=email,
            name=name,
            password_hash=hash_password(password),
            role=role,
            workspace_id=workspace_id,
        )
