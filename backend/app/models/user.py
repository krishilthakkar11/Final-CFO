from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import datetime
from app.core.db import Base
from app.models.user_company import UserCompanyAssociation
from app.models.company import Company

class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(255), nullable=False, unique=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="viewer") # admin or viewer
    is_active = Column(Boolean, default=True) # Used for soft-delete
    is_super_admin = Column(Boolean, nullable=False, default=False, server_default="false")
    
    # Forgot Password / Session Invalidation fields
    reset_token_hash = Column(String(255), nullable=True)
    reset_token_expires_at = Column(DateTime, nullable=True)
    token_version = Column(Integer, nullable=False, default=1, server_default="1")

    # User Profile fields
    avatar_url = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    companies = relationship("Company", secondary="user_company_associations", backref="users")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
