from io import BytesIO
from uuid import UUID

from fastapi import APIRouter, Depends, status
from redis import Redis
from rq import Queue

from app.api.deps import get_redis_client, get_rq_queue, rate_limiter_dependency
from app.models.requests import AnalyzeImageRequest
from app.models.responses import AnalyzeImageResponse
from app.services.hashing import get_image_hash
from app.services.image_loader import load_image_from_request
from app.services.job_service import enqueue_analysis_job
from app.services.status_service import get_job_status


router = APIRouter()


@router.post(
    "/analyze-image",
    summary="Submit image for analysis",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=AnalyzeImageResponse,
)
async def analyze_image(
    payload: AnalyzeImageRequest,
    _: None = Depends(rate_limiter_dependency),
    redis: Redis = Depends(get_redis_client),
    queue: Queue = Depends(get_rq_queue),
) -> AnalyzeImageResponse:
    """Submit an image for asynchronous analysis.

    Returns a job identifier and its initial status. When a cached
    result is available, the job may already be marked as COMPLETED and
    flagged as coming from the cache.
    """

    image = load_image_from_request(
        payload.image_data, str(payload.image_url) if payload.image_url else None
    )
    image_hash = get_image_hash(image)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    image_bytes = buffer.getvalue()

    job_id_str = await enqueue_analysis_job(image_hash, image_bytes, redis, queue)

    # Determine the current status and cache flag (COMPLETED when
    # fulfilled directly from cache).
    job_snapshot = get_job_status(redis, job_id_str)

    return AnalyzeImageResponse(
        job_id=UUID(job_snapshot["job_id"]),
        status=job_snapshot["status"],
        from_cache=bool(job_snapshot.get("cached")),
    )
