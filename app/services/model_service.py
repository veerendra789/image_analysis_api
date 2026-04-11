"""Model loading and inference service.

By default this module uses a lazily-loaded ``torchvision`` ResNet-18
model when the ``torch`` stack is available (as in the development
environment). In environments where those dependencies are not
installed—such as the lightweight runtime Docker image—it falls back
to a simple heuristic classifier implemented in pure Python.
"""

from typing import Any, Dict, Optional

from PIL import Image

try:  # Optional heavy dependency
	import torch
	from torchvision import models
except Exception:  # pragma: no cover - exercised in minimal runtime image
	torch = None  # type: ignore[assignment]
	models = None  # type: ignore[assignment]


_MODEL: Optional[Any] = None
_TRANSFORMS = None
_IDX_TO_LABEL: Optional[Dict[int, str]] = None


def load_model() -> Any:
	"""Load and cache the pre-trained image classification model.

	Uses ResNet-18 with ImageNet weights from ``torchvision``. The
	model is placed into evaluation mode and kept in a module-level
	variable for reuse across predictions.
	"""

	global _MODEL, _TRANSFORMS, _IDX_TO_LABEL

	if _MODEL is not None:
		return _MODEL

	# If torch/torchvision are unavailable (e.g. in the runtime Docker
	# image), fall back to a lightweight heuristic model rather than
	# failing to import. This still provides a label and confidence
	# score, which is sufficient for demonstrating the serving
	# architecture.
	if torch is None or models is None:  # type: ignore[truthy-function]
		class _HeuristicModel:  # pragma: no cover - trivial logic
			def __call__(self, image: Image.Image) -> Dict[str, Any]:
				# Very small heuristic: classify based on average
				# brightness of the image.
				grayscale = image.convert("L")
				pixels = list(grayscale.getdata())
				avg = sum(pixels) / len(pixels)
				if avg > 128:
					return {"label": "bright_image", "confidence": 0.9}
				return {"label": "dark_image", "confidence": 0.9}

		_MODEL = _HeuristicModel()  # type: ignore[assignment]
		return _MODEL

	# Full torch/torchvision path for development and testing
	weights = models.ResNet18_Weights.DEFAULT  # type: ignore[attr-defined]
	model = models.resnet18(weights=weights)
	model.eval()

	_MODEL = model
	_TRANSFORMS = weights.transforms()
	_IDX_TO_LABEL = {i: c for i, c in enumerate(weights.meta["categories"])}

	return _MODEL


def predict(image: Image.Image) -> Dict[str, Any]:
	"""Run inference on the given PIL image.

	Returns a dictionary containing the predicted label and confidence
	score (as a float in the range [0, 1]).
	"""

	global _TRANSFORMS, _IDX_TO_LABEL

	model = load_model()

	# Heuristic fallback path (runtime image without torch/torchvision)
	if torch is None or models is None or _TRANSFORMS is None or _IDX_TO_LABEL is None:  # type: ignore[truthy-function]
		if hasattr(model, "__call__"):
			return model(image)  # type: ignore[no-any-return]

	assert torch is not None
	assert _TRANSFORMS is not None and _IDX_TO_LABEL is not None

	transform = _TRANSFORMS
	input_tensor = transform(image).unsqueeze(0)

	with torch.no_grad():
		outputs = model(input_tensor)  # type: ignore[misc]
		probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
		confidence, index = torch.max(probabilities, dim=0)

	label = _IDX_TO_LABEL[int(index)]

	return {
		"label": label,
		"confidence": float(confidence.item()),
	}

