"""Dependency lấy danh tính đăng nhập và kiểm phân quyền RBAC."""

from fastapi import Depends, Request

from recommendation.domain.errors import AppError


def current_actor(request: Request) -> dict:
    actor = getattr(request.state, "actor", None)
    if actor is None:
        raise AppError("unauthorized", "Vui lòng đăng nhập để sử dụng Mây Picks.", 401)
    return actor


def require_roles(*roles: str):
    allowed = set(roles)

    def checker(actor: dict = Depends(current_actor)) -> dict:
        if actor["role"] not in allowed:
            raise AppError(
                "forbidden",
                "Tài khoản hiện tại không có quyền quản trị thao tác này.",
                403,
            )
        return actor

    return checker
