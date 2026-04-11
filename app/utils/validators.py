"""Input validation helpers for the API."""

import base64
from typing import Tuple

import httpx

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError, InvalidImageError


def _get_limits() -> Tuple[int, float]:
	"""Return configured limits for image size and download timeout."""

	settings = get_settings()
	return settings.MAX_IMAGE_BYTES, float(settings.IMAGE_DOWNLOAD_TIMEOUT_SECONDS)


def validate_base64_image_payload(data: str) -> bytes:
	"""Validate and decode a base64-encoded image payload.

	Ensures the decoded payload does not exceed the configured maximum
	size. Raises InvalidImageError for malformed or oversized payloads.
	"""

	max_bytes, _ = _get_limits()

	try:
		decoded = base64.b64decode(data, validate=True)
	except (base64.binascii.Error, ValueError) as exc:  # type: ignore[attr-defined]
		raise InvalidImageError("Invalid base64 image data") from exc

	if len(decoded) == 0:
		raise InvalidImageError("Image data is empty")

	if len(decoded) > max_bytes:
		raise InvalidImageError("Image data exceeds maximum allowed size")

	return decoded


def fetch_and_validate_image_from_url(url: str) -> bytes:
	"""Fetch an image from the given URL and validate it.

	- Enforces an overall size limit based on MAX_IMAGE_BYTES.
	- Ensures the Content-Type looks like an image/* type.
	- Raises InvalidImageError for invalid images or ExternalServiceError
	  for upstream/network errors.
	"""

	max_bytes, timeout = _get_limits()

	try:
		with httpx.Client(timeout=timeout, follow_redirects=True) as client:
			response = client.get(url)
	except httpx.RequestError as exc:
		raise ExternalServiceError(f"Failed to fetch image from URL: {exc}") from exc

	if response.status_code >= 400:
		raise ExternalServiceError(
			f"Image URL responded with HTTP {response.status_code}"
		)

	content_type = response.headers.get("content-type", "")
	if not content_type.startswith("image/"):
		raise InvalidImageError("URL does not point to an image resource")

	content = response.content

	if not content:
		raise InvalidImageError("Downloaded image is empty")

	if len(content) > max_bytes:
		raise InvalidImageError("Downloaded image exceeds maximum allowed size")

	return content

