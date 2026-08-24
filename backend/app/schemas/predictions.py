from pydantic import BaseModel, ConfigDict
from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import UUID

class PredictionResponse(BaseModel):
    risk_score: float
    risk_level: str
    predicted_resolution_time: Optional[float] = None
    contributing_factors: Optional[Dict[str, float]] = None
    model_version_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SimilarIssueResponse(BaseModel):
    issue_id: UUID
    external_issue_id: str
    title: str
    resolution_time_days: Optional[float] = None
    status: str
    similarity_score: float
