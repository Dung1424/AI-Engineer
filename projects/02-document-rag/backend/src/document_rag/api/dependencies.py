"""Danh tính và quyền kho luôn lấy từ phiên đã xác thực ở backend."""

from fastapi import Request


def current_owner(request: Request):
    return request.app.state.auth.identity(request)["workspace_id"]
