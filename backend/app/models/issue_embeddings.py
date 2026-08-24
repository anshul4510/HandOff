from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
import uuid
import datetime
from .base import Base

class IssueEmbedding(Base):
    __tablename__ = 'issue_embeddings'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    issue_id = Column(UUID(as_uuid=True), ForeignKey('issues.id'), unique=True, nullable=False)
    embedding_model_version = Column(String, nullable=False)
    vector_store_id = Column(String, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
