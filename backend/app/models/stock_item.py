from sqlalchemy import Column, String, DateTime, Numeric, ForeignKey, UniqueConstraint, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base

class StockItem(Base):
    __tablename__ = "stock_items"

    stock_item_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    stock_group_name = Column(String(255), nullable=True)
    uom = Column(String(50), nullable=True)
    opening_balance = Column(Numeric(15, 4), default=0.0)
    opening_rate = Column(Numeric(15, 4), default=0.0)
    opening_value = Column(Numeric(15, 4), default=0.0)
    tally_fields = Column(JSONB, nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Unique stock item name per company
    __table_args__ = (
        UniqueConstraint('company_id', 'name', name='uq_company_stock_item_name'),
    )
