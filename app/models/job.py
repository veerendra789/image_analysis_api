"""Job-related schemas used internally and in documentation."""

from typing import Optional

from uuid import UUID

from pydantic import BaseModel

from app.core.constants import JobStatus
from app.models.responses import AnalysisResult


class JobInfo(BaseModel):
	"""Internal representation of a job and its current state."""

	job_id: UUID
	status: JobStatus
	result: Optional[AnalysisResult] = None
	cached: bool = False

