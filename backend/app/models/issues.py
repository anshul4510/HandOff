from sqlalchemy import Column, String, Text, DateTime, ForeignKey
import uuid
from sqlalchemy.dialects.postgresql import UUID
import datetime
from .base import Base

class Issue(Base):
    __tablename__ = 'issues'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_issue_id = Column(String, unique=True, nullable=False)
    project_id = Column(UUID(as_uuid=True), ForeignKey('projects.id'), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(String, nullable=True)
    issue_type = Column(String, nullable=True)
    current_status = Column(String, nullable=False, index=True)
    assignee = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
