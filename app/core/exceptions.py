class InvalidImageError(Exception):
    """Raised when an image payload is invalid or cannot be processed."""


class RateLimitExceeded(Exception):
    """Raised when a client exceeds the configured rate limit."""

    def __init__(self, message: str, *, retry_after: int) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class JobNotFoundError(Exception):
    """Raised when a requested job ID does not exist."""


class ExternalServiceError(Exception):
    """Raised when an external dependency (e.g., Redis) fails."""
