from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base

class Currency(Base):
    __tablename__ = "currencies"

    currency_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    symbol = Column(String(50), nullable=False)  # e.g., '₹', '$'
    formal_name = Column(String(255), nullable=True)  # e.g., 'INR', 'USD'
    tally_fields = Column(JSONB, nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Unique currency symbol per company
    __table_args__ = (
        UniqueConstraint('company_id', 'symbol', name='uq_company_currency_symbol'),
    )
