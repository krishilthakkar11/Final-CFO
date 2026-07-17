from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base

class StockGroup(Base):
    __tablename__ = "stock_groups"

    stock_group_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    parent_name = Column(String(255), nullable=True)
    tally_fields = Column(JSONB, nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Unique stock group name per company
    __table_args__ = (
        UniqueConstraint('company_id', 'name', name='uq_company_stock_group_name'),
    )
