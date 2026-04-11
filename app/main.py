from fastapi import FastAPI

from app.api.routes import analyze, health, status
from app.core.logging import init_logging
from app.middleware.error_handler import register_exception_handlers
from app.middleware.request_logging import RequestLoggingMiddleware


def create_app() -> FastAPI:
    """Application factory for the Image Analysis API."""
    init_logging()
    app = FastAPI(title="Image Analysis API", version="0.1.0")

    # Middleware
    app.add_middleware(RequestLoggingMiddleware)

    app.include_router(health.router, tags=["health"])
    app.include_router(analyze.router, tags=["analysis"])
    app.include_router(status.router, tags=["analysis"])

    # Exception handlers
    register_exception_handlers(app)

    return app


app = create_app()
