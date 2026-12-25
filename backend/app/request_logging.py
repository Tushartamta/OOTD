import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("app.http")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:10]
        path = request.url.path
        method = request.method
        started = time.perf_counter()

        logger.info("start request_id=%s method=%s path=%s", request_id, method, path)
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - started) * 1000
            logger.exception(
                "error request_id=%s method=%s path=%s duration_ms=%.1f",
                request_id,
                method,
                path,
                duration_ms,
            )
            raise

        duration_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "end request_id=%s method=%s path=%s status=%s duration_ms=%.1f",
            request_id,
            method,
            path,
            response.status_code,
            duration_ms,
        )
        response.headers["X-Request-Id"] = request_id
        return response