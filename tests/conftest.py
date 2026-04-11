"""Pytest fixtures for the image-analysis-api project."""

import base64
from io import BytesIO
from typing import Generator, Tuple

import fakeredis
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import create_app


@pytest.fixture(scope="session")
def redis_client() -> fakeredis.FakeRedis:
	"""Provide a shared in-memory Redis instance for tests."""

	return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture(autouse=True)
def _patch_redis(redis_client: fakeredis.FakeRedis, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Patch Redis client factory and FastAPI deps to use fakeredis.

	This ensures tests do not require a real Redis server.
	"""

	from app.api import deps as deps_module
	from app.db import redis as redis_module

	def _create_fake_client(*_: object, **__: object) -> fakeredis.FakeRedis:
		return redis_client

	# Patch the low-level factory and the higher-level dependency to
	# ensure all Redis access goes through fakeredis.
	monkeypatch.setattr(redis_module, "create_redis_client", _create_fake_client)
	monkeypatch.setattr(
		deps_module, "create_redis_client", _create_fake_client, raising=False
	)

	# Clear cached dependencies so they pick up the patched factory.
	deps_module.get_redis_client.cache_clear()
	deps_module.get_rq_queue.cache_clear()


@pytest.fixture(scope="session")
def app() -> Generator:
	"""Create a FastAPI application for use with TestClient."""

	application = create_app()
	yield application


@pytest.fixture()
def client(app) -> TestClient:  # type: ignore[override]
	"""FastAPI TestClient bound to the application fixture."""

	return TestClient(app)


@pytest.fixture(scope="session")
def sample_image_bytes() -> Tuple[bytes, str]:
	"""Generate a small RGB image and return its bytes and base64 string."""

	img = Image.new("RGB", (32, 32), color=(255, 0, 0))
	buf = BytesIO()
	img.save(buf, format="PNG")
	data = buf.getvalue()
	b64 = base64.b64encode(data).decode("ascii")
	return data, b64

