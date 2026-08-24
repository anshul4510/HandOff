from sqlalchemy import Column, String, DateTime
import uuid
from sqlalchemy.dialects.postgresql import UUID
import datetime
from .base import Base

class Project(Base):
    __tablename__ = 'projects'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    key = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
