"""Image loading utilities (from base64 or URL)."""

from io import BytesIO
from typing import Optional

from PIL import Image, UnidentifiedImageError

from app.core.exceptions import InvalidImageError
from app.utils.validators import (
	fetch_and_validate_image_from_url,
	validate_base64_image_payload,
)


def load_image_from_request(
	image_data: Optional[str], image_url: Optional[str]
) -> Image.Image:
	"""Load a PIL image from either base64 data or a URL.

	Exactly one of ``image_data`` or ``image_url`` should be provided;
	this is enforced at the Pydantic layer, but this function still
	defends against invalid combinations.
	"""

	raw_bytes: Optional[bytes] = None

	if image_data:
		raw_bytes = validate_base64_image_payload(image_data)
	elif image_url:
		raw_bytes = fetch_and_validate_image_from_url(image_url)

	if raw_bytes is None:
		raise InvalidImageError("No image source was provided")

	try:
		with Image.open(BytesIO(raw_bytes)) as img:
			# Normalize to a consistent format (RGB) to simplify
			# downstream processing and hashing.
			return img.convert("RGB")
	except (UnidentifiedImageError, OSError) as exc:
		raise InvalidImageError("Provided data is not a valid image") from exc

