from io import BytesIO
from uuid import UUID

from PIL import Image

from app.services.cache_service import set_cached_result
from app.services.hashing import get_image_hash


def test_cache_flow_reuses_cached_result(client, redis_client, sample_image_bytes):
    img_bytes, b64 = sample_image_bytes

    # First call establishes a baseline job for this image.
    resp1 = client.post("/analyze-image", json={"image_data": b64})
    assert resp1.status_code == 202
    job1 = resp1.json()

    # Simulate the worker completing analysis and populating the cache
    # for this image hash.
    with Image.open(BytesIO(img_bytes)) as img:
        image = img.convert("RGB")
    image_hash = get_image_hash(image)
    cached_payload = {"label": "cached", "confidence": 0.88}
    set_cached_result(redis_client, image_hash, cached_payload)

    # Second call with the same image should now be fulfilled directly
    # from cache via enqueue_analysis_job logic.
    resp2 = client.post("/analyze-image", json={"image_data": b64})
    assert resp2.status_code == 202
    job2 = resp2.json()

    assert UUID(job1["job_id"]) != UUID(job2["job_id"])  # new job id
    assert job2["status"] == "COMPLETED"
    assert job2["from_cache"] is True

    # The status endpoint for the cached job should also report
    # COMPLETED with cached=True and expose the cached result.
    status_resp = client.get(f"/analysis-status/{job2['job_id']}")
    assert status_resp.status_code == 200
    status_body = status_resp.json()
    assert status_body["status"] == "COMPLETED"
    assert status_body["cached"] is True
    assert status_body["result"]["label"] == "cached"
