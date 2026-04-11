"""Global error handling for the API."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette import status

from app.core.exceptions import (
	ExternalServiceError,
	InvalidImageError,
	JobNotFoundError,
	RateLimitExceeded,
)


def register_exception_handlers(app: FastAPI) -> None:
	"""Register application-wide exception handlers on the FastAPI app."""

	@app.exception_handler(InvalidImageError)
	async def invalid_image_handler(  # type: ignore[unused-ignore]
		request: Request, exc: InvalidImageError
	) -> JSONResponse:
		return JSONResponse(
			status_code=status.HTTP_400_BAD_REQUEST,
			content={"detail": str(exc)},
		)

	@app.exception_handler(RateLimitExceeded)
	async def rate_limit_handler(  # type: ignore[unused-ignore]
		request: Request, exc: RateLimitExceeded
	) -> JSONResponse:
		headers = {"Retry-After": str(exc.retry_after)}
		return JSONResponse(
			status_code=status.HTTP_429_TOO_MANY_REQUESTS,
			content={"detail": str(exc)},
			headers=headers,
		)

	@app.exception_handler(JobNotFoundError)
	async def job_not_found_handler(  # type: ignore[unused-ignore]
		request: Request, exc: JobNotFoundError
	) -> JSONResponse:
		return JSONResponse(
			status_code=status.HTTP_404_NOT_FOUND,
			content={"detail": str(exc)},
		)

	@app.exception_handler(ExternalServiceError)
	async def external_service_handler(  # type: ignore[unused-ignore]
		request: Request, exc: ExternalServiceError
	) -> JSONResponse:
		# Upstream dependencies (Redis, HTTP services, etc.) failed in a
		# way that makes the API temporarily unavailable. Surface this as
		# a 503 while keeping the message high level.
		return JSONResponse(
			status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
			content={"detail": str(exc)},
		)

	@app.exception_handler(Exception)
	async def generic_error_handler(  # type: ignore[unused-ignore]
		request: Request, exc: Exception
	) -> JSONResponse:
		# Fallback handler that avoids leaking internal details.
		return JSONResponse(
			status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
			content={"detail": "Internal server error"},
		)

