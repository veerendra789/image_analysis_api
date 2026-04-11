"""Pydantic response models for public API endpoints."""

from typing import Optional

from uuid import UUID

from pydantic import BaseModel

from app.core.constants import JobStatus


class AnalyzeImageResponse(BaseModel):
	"""Response body for the /analyze-image endpoint."""

	job_id: UUID
	status: JobStatus
	from_cache: bool = False

	class Config:
		schema_extra = {
			"example": {
				"job_id": "550e8400-e29b-41d4-a716-446655440000",
				"status": "PENDING",
				"from_cache": False,
			}
		}


class AnalysisResult(BaseModel):
	"""Model describing the output of the classifier."""

	label: str
	confidence: float


class AnalysisStatusResponse(BaseModel):
	"""Response body for the /analysis-status/{job_id} endpoint."""

	job_id: UUID
	status: JobStatus
	result: Optional[AnalysisResult] = None
	error: Optional[str] = None
	cached: bool = False


class HealthCheckResponse(BaseModel):
	"""Response body for the /health endpoint."""

	status: str
	redis: str
	queue: str

