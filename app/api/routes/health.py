import logging

from fastapi import APIRouter, Depends
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue

from app.api.deps import get_redis_client, get_rq_queue
from app.models.responses import HealthCheckResponse


router = APIRouter()

logger = logging.getLogger(__name__)


@router.get(
    "/health",
    summary="Health check",
    tags=["health"],
    response_model=HealthCheckResponse,
)
async def health_check(
    redis_client: Redis = Depends(get_redis_client),
    queue: Queue = Depends(get_rq_queue),
) -> HealthCheckResponse:
    """Readiness probe that verifies basic Redis connectivity.

    If Redis is available, this returns an overall status of "ok". If
    Redis is unreachable, the endpoint still responds gracefully with a
    degraded status so orchestrators can react appropriately.
    """

    redis_status = "up"
    queue_status = "up"
    overall_status = "ok"

    try:
        redis_client.ping()
    except (RedisError, Exception) as exc:
        # Treat any unexpected error from Redis as a degraded dependency
        logger.warning("redis health check failed", extra={"error": str(exc)})
        redis_status = "down"
        queue_status = "down"
        overall_status = "degraded"

    return HealthCheckResponse(
        status=overall_status,
        redis=redis_status,
        queue=queue_status,
    )

