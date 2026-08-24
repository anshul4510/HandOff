from pydantic import BaseModel, ConfigDict
from uuid import UUID
from typing import Optional

class WorkflowStageResponse(BaseModel):
    id: UUID
    name: str
    category: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
