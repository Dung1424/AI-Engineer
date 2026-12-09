"""Phiên ẩn danh, giới hạn body và log metadata; không log nội dung ảnh/cookie."""

import hashlib
import json
import logging
import re
import secrets
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger("semantic_search.http")
COOKIE_NAME = "semantic_search_session"


class RequestMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, allowed_origins):
        super().__init__(app)
        self.allowed_origins = set(allowed_origins)

    async def dispatch(self, request, call_next):
        started = time.perf_counter()
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id
        token = request.cookies.get(COOKIE_NAME, "")
        new_session = re.fullmatch(r"[A-Za-z0-9_-]{43}", token) is None
        if new_session:
            token = secrets.token_urlsafe(32)
        request.state.owner_id = hashlib.sha256(token.encode()).hexdigest()
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin and origin not in self.allowed_origins:
                return self.error(
                    request_id, "origin_not_allowed", "Nguồn gửi yêu cầu không được cho phép.", 403
                )
            chunks = []
            size = 0
            async for chunk in request.stream():
                size += len(chunk)
                if size > (
                    5 * 1024 * 1024 + 65536
                    if request.url.path.endswith("/images/upload")
                    else 65536
                ):
                    return self.error(
                        request_id, "body_too_large", "Nội dung yêu cầu vượt giới hạn.", 413
                    )
                chunks.append(chunk)
            request._body = b"".join(chunks)
        try:
            response = await call_next(request)
        except Exception as error:
            logger.error(json.dumps({"request_id": request_id, "error_type": type(error).__name__}))
            response = self.error(
                request_id, "internal_error", "Ứng dụng gặp lỗi. Vui lòng thử lại.", 500
            )
        if new_session:
            response.set_cookie(
                COOKIE_NAME,
                token,
                max_age=60 * 60 * 24 * 30,
                httponly=True,
                samesite="strict",
                secure=False,
                path="/api",
            )
        response.headers["X-Request-ID"] = request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        logger.info(
            json.dumps(
                {
                    "request_id": request_id,
                    "method": request.method,
                    "route": request.scope.get("route").path
                    if request.scope.get("route")
                    else "unmatched",
                    "status_code": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                }
            )
        )
        return response

    @staticmethod
    def error(request_id, code, message, status):
        return JSONResponse(
            {"error": {"code": code, "message": message, "request_id": request_id}},
            status_code=status,
        )
