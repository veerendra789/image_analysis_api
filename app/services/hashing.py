"""Image hashing utilities for cache keys and deduplication."""

import hashlib
from io import BytesIO

from PIL import Image


def get_image_hash(image: Image.Image) -> str:
	"""Compute a stable SHA256 hash for the given image.

	The image is first normalized to RGB and resized to a modest,
	deterministic resolution so that visually identical images
	generate identical hashes even if their original encodings differ
	slightly.
	"""

	normalized = image.convert("RGB").resize((224, 224))
	buffer = BytesIO()
	normalized.save(buffer, format="PNG")
	data = buffer.getvalue()

	return hashlib.sha256(data).hexdigest()

