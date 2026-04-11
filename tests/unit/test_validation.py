import base64

import pytest

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError, InvalidImageError
from app.utils import validators


def test_validate_base64_image_payload_invalid_string_raises():
    with pytest.raises(InvalidImageError):
        validators.validate_base64_image_payload("not-base64")


def test_validate_base64_image_payload_empty_raises():
    """Empty decoded payload should be rejected as invalid image data."""

    empty_b64 = base64.b64encode(b"").decode("ascii")
    with pytest.raises(InvalidImageError):
        validators.validate_base64_image_payload(empty_b64)


def test_validate_base64_image_payload_oversize_raises(monkeypatch):
    data = b"x" * 20
    b64 = base64.b64encode(data).decode("ascii")

    class DummySettings:
        MAX_IMAGE_BYTES = 10
        IMAGE_DOWNLOAD_TIMEOUT_SECONDS = 5.0

    monkeypatch.setattr(
        validators, "get_settings", lambda: DummySettings(), raising=False
    )

    with pytest.raises(InvalidImageError):
        validators.validate_base64_image_payload(b64)


class _DummyResponse:
    def __init__(self, status_code: int, content_type: str, content: bytes):
        self.status_code = status_code
        self.headers = {"content-type": content_type}
        self.content = content


class _DummyClient:
    def __init__(self, response: _DummyResponse):
        self._response = response

    def get(self, url: str):  # noqa: ARG002
        return self._response

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):  # noqa: D401, ANN001, ANN201
        return False


def test_fetch_and_validate_image_from_url_non_image_raises(monkeypatch):
    from app.utils import validators as v

    resp = _DummyResponse(200, "text/plain", b"hello")

    monkeypatch.setattr(v.httpx, "Client", lambda *a, **kw: _DummyClient(resp))

    with pytest.raises(InvalidImageError):
        v.fetch_and_validate_image_from_url("http://example.com/file.txt")


def test_fetch_and_validate_image_from_url_http_error(monkeypatch):
    from app.utils import validators as v

    resp = _DummyResponse(404, "image/png", b"data")

    monkeypatch.setattr(v.httpx, "Client", lambda *a, **kw: _DummyClient(resp))

    with pytest.raises(ExternalServiceError):
        v.fetch_and_validate_image_from_url("http://example.com/missing.png")
