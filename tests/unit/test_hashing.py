from io import BytesIO

from PIL import Image

from app.services.hashing import get_image_hash


def test_get_image_hash_deterministic():
    img = Image.new("RGB", (16, 16), color=(255, 0, 0))
    h1 = get_image_hash(img)
    h2 = get_image_hash(img)
    assert h1 == h2


def test_get_image_hash_differs_for_different_images():
    img1 = Image.new("RGB", (16, 16), color=(255, 0, 0))
    img2 = Image.new("RGB", (16, 16), color=(0, 255, 0))

    h1 = get_image_hash(img1)
    h2 = get_image_hash(img2)
    assert h1 != h2
