from io import BytesIO

from PIL import Image

from app.services import model_service


class DummyModel:
    def __call__(self, image: Image.Image) -> dict:
        return {"label": "dummy", "confidence": 0.9}


def test_predict_uses_model_fallback_path():
    """predict should delegate to the model callable in fallback mode.

    This verifies the non-torch heuristic path by injecting a dummy
    model and clearing the transform/label metadata so that
    model_service.predict uses the lightweight path instead of the
    full torch pipeline.
    """

    model_service._MODEL = DummyModel()  # type: ignore[attr-defined]
    model_service._TRANSFORMS = None  # type: ignore[attr-defined]
    model_service._IDX_TO_LABEL = None  # type: ignore[attr-defined]

    img = Image.new("RGB", (32, 32), color=(255, 0, 0))

    result = model_service.predict(img)

    assert result["label"] == "dummy"
    assert 0.0 <= result["confidence"] <= 1.0


def test_load_model_caches_instance(monkeypatch):
    """load_model should cache and return the same instance.

    This test exercises the cache semantics without depending on
    torch/torchvision by forcing the heuristic path and asserting that
    repeated calls to load_model() return the same object.
    """

    # Force heuristic path regardless of environment
    monkeypatch.setattr(model_service, "torch", None, raising=False)
    monkeypatch.setattr(model_service, "models", None, raising=False)
    model_service._MODEL = None  # type: ignore[attr-defined]

    first = model_service.load_model()
    second = model_service.load_model()

    assert first is second
