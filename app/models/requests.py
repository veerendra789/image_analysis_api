"""Pydantic request models for the public API."""

from typing import Optional

from pydantic import AnyUrl, BaseModel, root_validator


class AnalyzeImageRequest(BaseModel):
	"""Request body for the /analyze-image endpoint.

	Exactly one of ``image_data`` (base64-encoded image) or ``image_url``
	must be provided. Validation here ensures that later business logic
	can assume a single, well-defined source of image bytes.
	"""

	image_data: Optional[str] = None
	image_url: Optional[AnyUrl] = None

	@root_validator(pre=True)
	def ensure_exactly_one_source(cls, values):  # type: ignore[override]
		image_data = values.get("image_data")
		image_url = values.get("image_url")

		if bool(image_data) == bool(image_url):
			raise ValueError(
				"Exactly one of 'image_data' or 'image_url' must be provided."
			)

		return values

	class Config:
		schema_extra = {
			"examples": [
				{
					"summary": "Image by URL",
					"description": "Submit an image using a public HTTP(S) URL.",
					"value": {
						"image_url": "https://example.com/sample-image.jpg",
					}
				},
				{
					"summary": "Image as base64",
					"description": "Submit an image using base64-encoded bytes.",
					"value": {
						"image_data": "<BASE64_IMAGE_DATA>",
					}
				},
			]
		}

