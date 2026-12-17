"""Dependencies kiểm tra đăng nhập và phân quyền RBAC trên các route API."""

from fastapi import Request

from image_review.domain.errors import AppError


def current_actor(request: Request) -> dict:
    return request.app.state.auth.current_actor(request)


def require_roles(*allowed_roles: str):
    def checker(request: Request) -> dict:
        actor = request.app.state.auth.current_actor(request)
        if actor["role"] not in allowed_roles:
            raise AppError(
                "forbidden",
                "Tài khoản của bạn không có quyền thực hiện thao tác này.",
                403,
            )
        return actor

    return checker
