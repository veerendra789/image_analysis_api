from uuid import UUID

from fastapi import APIRouter, Depends
from redis import Redis

from app.api.deps import get_redis_client
from app.core.constants import JobStatus
from app.models.responses import AnalysisResult, AnalysisStatusResponse
from app.services.status_service import get_job_status


router = APIRouter()


@router.get(
    "/analysis-status/{job_id}",
    summary="Get analysis status",
    response_model=AnalysisStatusResponse,
)
async def analysis_status(job_id: UUID, redis: Redis = Depends(get_redis_client)) -> AnalysisStatusResponse:
    """Return the current status and, when available, the result for a job.

    The endpoint exposes the full job lifecycle (PENDING, PROCESSING,
    COMPLETED, FAILED). For failed jobs, an ``error`` message is
    included when available.
    """

    snapshot = get_job_status(redis, str(job_id))
    status_value = snapshot["status"]

    raw_result = snapshot.get("result")
    result_model = None
    error: str | None = None

    if isinstance(raw_result, dict):
        if {"label", "confidence"}.issubset(raw_result.keys()):
            result_model = AnalysisResult(**raw_result)
        elif "error" in raw_result and status_value == JobStatus.FAILED.value:
            # Surface error details for failed jobs
            error = str(raw_result["error"])

    return AnalysisStatusResponse(
        job_id=job_id,
        status=status_value,
        result=result_model,
        error=error,
        cached=bool(snapshot.get("cached")),
    )
