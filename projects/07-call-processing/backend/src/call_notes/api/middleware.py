"""Middleware xác thực cookie, kiểm Origin/CSRF constant-time và giới hạn dung lượng body."""

import hmac
import json
import logging
import secrets
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger("call_notes.http")
SESSION_COOKIE = "call_notes_auth_session"
ANON_CSRF_COOKIE = "call_notes_csrf"


class RequestMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, allowed_origins, cookie_secure: bool = False):
        super().__init__(app)
        self.allowed_origins = set(allowed_origins)
        self.cookie_secure = cookie_secure

    async def dispatch(self, request, call_next):
        started = time.perf_counter()
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id

        raw_session = request.cookies.get(SESSION_COOKIE, "")
        actor = request.app.state.auth.resolve(raw_session) if raw_session else None
        request.state.actor = actor

        anon_csrf = request.cookies.get(ANON_CSRF_COOKIE, "")
        set_anon_csrf = False
        if not anon_csrf:
            anon_csrf = secrets.token_hex(24)
            set_anon_csrf = True
        expected_csrf = actor["csrf_token"] if actor is not None else anon_csrf
        request.state.csrf_token = expected_csrf

        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin and origin not in self.allowed_origins:
                return self.error(
                    request_id, "origin_not_allowed", "Nguồn gửi yêu cầu không được cho phép.", 403
                )
            sent_csrf = request.headers.get("x-csrf-token", "")
            if not sent_csrf or not hmac.compare_digest(sent_csrf, expected_csrf):
                return self.error(
                    request_id,
                    "csrf_failed",
                    "Thiếu hoặc sai mã bảo vệ CSRF. Tải lại trang rồi thử lại.",
                    403,
                )
            limit = 15 * 1024 * 1024 + 65536 if request.url.path.endswith("/upload") else 262144
            chunks = []
            size = 0
            async for chunk in request.stream():
                size += len(chunk)
                if size > limit:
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

        if set_anon_csrf:
            response.set_cookie(
                ANON_CSRF_COOKIE,
                anon_csrf,
                max_age=60 * 60 * 24 * 7,
                httponly=True,
                samesite="strict",
                secure=self.cookie_secure,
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
