"""Request/response logging middleware."""

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


logger = logging.getLogger("request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):  # type: ignore[override]
        start = time.time()
        response: Response = await call_next(request)
        duration_ms = (time.time() - start) * 1000.0

        client_ip = request.client.host if request.client else "unknown"
        job_id = request.path_params.get("job_id") if hasattr(request, "path_params") else None

        logger.info(
            "event=request method=%s path=%s status=%s duration_ms=%.2f client_ip=%s job_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            client_ip,
            job_id,
        )

        return response

