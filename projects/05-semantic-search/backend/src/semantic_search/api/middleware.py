"""Middleware phiên xác thực, kiểm Origin/CSRF, giới hạn body và log metadata an toàn."""

import json
import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from semantic_search.domain.errors import AppError

logger = logging.getLogger("semantic_search.http")
COOKIE_NAME = "semantic_search_session"
IMAGE_UPLOAD_PATHS = ("/images/upload", "/search/by-image")


class RequestMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, allowed_origins):
        super().__init__(app)
        self.allowed_origins = set(allowed_origins)

    async def dispatch(self, request, call_next):
        started = time.perf_counter()
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id
        auth_service = request.app.state.auth
        settings = request.app.state.settings

        raw_cookie = request.cookies.get(COOKIE_NAME, "")
        session_data, new_raw_token = auth_service.ensure_session(raw_cookie)
        request.state.session_data = session_data
        request.state.user = session_data.get("user")
        request.state.owner_id = (
            session_data["user"]["workspace_id"] if session_data.get("user") else ""
        )

        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin and origin not in self.allowed_origins:
                return self.error(
                    request_id, "origin_not_allowed", "Nguồn gửi yêu cầu không được cho phép.", 403
                )
            try:
                auth_service.verify_csrf(session_data, request.headers.get("x-csrf-token", ""))
            except AppError as err:
                return self.error(request_id, err.code, err.message, err.status)

            is_image_body = any(request.url.path.endswith(p) for p in IMAGE_UPLOAD_PATHS)
            limit = 5 * 1024 * 1024 + 65536 if is_image_body else 65536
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

        if new_raw_token and "set-cookie" not in {k.lower() for k in response.headers.keys()}:
            response.set_cookie(
                COOKIE_NAME,
                new_raw_token,
                max_age=settings.session_hours * 3600,
                httponly=True,
                samesite="strict",
                secure=settings.cookie_secure,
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
