from sqlalchemy import Column, String
import uuid
from sqlalchemy.dialects.postgresql import UUID
from .base import Base

class WorkflowStage(Base):
    __tablename__ = 'workflow_stages'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, nullable=False)
    category = Column(String, nullable=True)
