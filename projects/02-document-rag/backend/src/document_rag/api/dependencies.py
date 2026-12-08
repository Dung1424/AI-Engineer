"""Scope phiên đã được middleware tạo; workspace được tạo idempotently khi dùng API."""

from fastapi import Request


def current_owner(request: Request):
    owner_id = request.state.owner_id
    request.app.state.library_repository.ensure_workspace(owner_id)
    return owner_id
