from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID

class IssueBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: Optional[str] = None
    issue_type: Optional[str] = None
    current_status: str
    assignee: Optional[str] = None

class IssueCreate(IssueBase):
    external_issue_id: str
    project_id: UUID

class IssueResponse(IssueBase):
    id: UUID
    external_issue_id: str
    project_id: UUID
    created_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class EventResponse(BaseModel):
    id: UUID
    event_type: str
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    timestamp: datetime
    metadata_: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

class IssueDetailResponse(IssueResponse):
    events: List[EventResponse] = []
