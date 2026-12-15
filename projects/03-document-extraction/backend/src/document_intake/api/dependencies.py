"""Dependencies trích xuất danh tính và quyền RBAC từ phiên đăng nhập ở backend."""

from fastapi import Request

from document_intake.domain.errors import AppError


def current_actor(request: Request) -> dict:
    return request.app.state.auth.current_actor(request)


def require_reviewer(request: Request) -> dict:
    actor = current_actor(request)
    if actor["role"] not in {"reviewer", "admin"}:
        raise AppError(
            "forbidden",
            "Vai trò nhập liệu (clerk) chỉ được sửa bản nháp; cần người duyệt (reviewer/admin) để phê duyệt hoặc từ chối.",
            403,
        )
    return actor
