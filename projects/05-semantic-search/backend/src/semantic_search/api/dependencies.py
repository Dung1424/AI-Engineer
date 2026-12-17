"""Phụ thuộc FastAPI cho phiên đăng nhập và kiểm vai trò RBAC."""

from fastapi import Depends, Request

from semantic_search.domain.errors import AppError


def current_actor(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if user is None:
        raise AppError("unauthorized", "Vui lòng đăng nhập để sử dụng kho tìm kiếm.", 401)
    return user


def require_roles(*allowed_roles: str):
    def _check(actor: dict = Depends(current_actor)) -> dict:
        if actor["role"] not in allowed_roles:
            raise AppError(
                "forbidden",
                "Vai trò hiện tại không có quyền thực hiện thao tác này.",
                403,
            )
        return actor

    return _check
