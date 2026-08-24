from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB, UUID
import uuid
from .base import Base

class IssueEvent(Base):
    __tablename__ = 'issue_events'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    issue_id = Column(UUID(as_uuid=True), ForeignKey('issues.id'), nullable=False)
    event_type = Column(String, nullable=False)
    previous_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    timestamp = Column(DateTime, nullable=False)
    metadata_ = Column(JSONB, nullable=True)

    __table_args__ = (
        Index('ix_issue_events_issue_id_timestamp', 'issue_id', 'timestamp'),
    )
