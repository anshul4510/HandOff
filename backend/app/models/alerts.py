from sqlalchemy import Column, String, Float, DateTime, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
import uuid
import datetime
from .base import Base

class Alert(Base):
    __tablename__ = 'alerts'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    issue_id = Column(UUID(as_uuid=True), ForeignKey('issues.id'), nullable=False)
    alert_type = Column(String, nullable=False)
    triggered_at = Column(DateTime, default=datetime.datetime.utcnow)
    threshold_value = Column(Float, nullable=True)
    status = Column(Enum('OPEN', 'ACKNOWLEDGED', 'RESOLVED', name='alert_statuses'), default='OPEN', index=True)
