from sqlalchemy import Column, String, DateTime
from sqlalchemy.dialects.postgresql import JSONB, UUID
import uuid
import datetime
from .base import Base

class ModelVersion(Base):
    __tablename__ = 'model_versions'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    training_date = Column(DateTime, default=datetime.datetime.utcnow)
    dataset_version = Column(String, nullable=True)
    feature_version = Column(String, nullable=True)
    metrics = Column(JSONB, nullable=True)
