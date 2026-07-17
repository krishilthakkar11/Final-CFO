from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import datetime
from app.core.db import Base

class Company(Base):
    __tablename__ = "companies"

    company_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), nullable=False, default=uuid.uuid4)  # Default UUID for development
    name = Column(String(255), nullable=False, unique=True)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)
    last_sync_time = Column(DateTime(timezone=True), nullable=True)
    
    # Capabilities Flags
    has_gst = Column(Boolean, default=False)
    has_stock = Column(Boolean, default=False)
    is_integrated = Column(Boolean, default=True)
    has_cost_centre = Column(Boolean, default=False)
    has_bill_wise = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationships
    logs = relationship("TallyXmlLog", back_populates="company", cascade="all, delete-orphan")
