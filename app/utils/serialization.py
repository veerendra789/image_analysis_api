"""Serialization helpers for storing objects in Redis."""

import json
from typing import Any


def dumps(value: Any) -> str:
	"""Serialize a Python object to a compact JSON string."""

	return json.dumps(value, separators=(",", ":"))


def loads(value: str) -> Any:
	"""Deserialize a JSON string to a Python object."""

	return json.loads(value)

