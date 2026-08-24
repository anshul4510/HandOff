from sqlalchemy import Column, String, DateTime, Enum
import uuid
from sqlalchemy.dialects.postgresql import UUID
import datetime
from .base import Base

class User(Base):
    __tablename__ = 'users'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum('ADMIN', 'MANAGER', 'MEMBER', name='user_roles'), nullable=False, default='MEMBER')
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
