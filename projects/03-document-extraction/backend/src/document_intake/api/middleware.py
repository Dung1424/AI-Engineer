"""Origin, CSRF, giới hạn body và log metadata; không log nội dung tài liệu/cookie."""

import json
import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from document_intake.domain.errors import AppError

logger = logging.getLogger("document_intake.http")


class RequestMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, allowed_origins):
        super().__init__(app)
        self.allowed_origins = set(allowed_origins)

    async def dispatch(self, request, call_next):
        started = time.perf_counter()
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin not in self.allowed_origins:
                return self.error(
                    request_id, "origin_not_allowed", "Nguồn gửi yêu cầu không được cho phép.", 403
                )
            try:
                request.app.state.auth.validate_write(request)
            except AppError as error:
                return self.error(request_id, error.code, error.message, error.status)
            chunks = []
            size = 0
            max_body = (
                4 * 1024 * 1024 + 65536
                if request.url.path.endswith("/documents/upload")
                else 131072
            )
            async for chunk in request.stream():
                size += len(chunk)
                if size > max_body:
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
        headers = {"Cache-Control": "no-store"}
        if status == 429:
            headers["Retry-After"] = "60"
        elif status == 503:
            headers["Retry-After"] = "1"
        return JSONResponse(
            {"error": {"code": code, "message": message, "request_id": request_id}},
            status_code=status,
            headers=headers,
        )
