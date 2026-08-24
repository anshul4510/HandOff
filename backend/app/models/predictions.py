from sqlalchemy import Column, Float, Enum, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB, UUID
import uuid
import datetime
from .base import Base

class Prediction(Base):
    __tablename__ = 'predictions'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    issue_id = Column(UUID(as_uuid=True), ForeignKey('issues.id'), nullable=False)
    risk_score = Column(Float, nullable=False)
    risk_level = Column(Enum('LOW', 'MEDIUM', 'HIGH', name='risk_levels'), nullable=False)
    predicted_resolution_time = Column(Float, nullable=True)
    contributing_factors = Column(JSONB, nullable=True)
    model_version_id = Column(UUID(as_uuid=True), ForeignKey('model_versions.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    __table_args__ = (
        Index('ix_predictions_issue_id_created_at', 'issue_id', 'created_at'),
    )
