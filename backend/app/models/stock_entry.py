from sqlalchemy import Column, String, DateTime, Numeric, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base

class StockEntry(Base):
    __tablename__ = "stock_entries"

    stock_entry_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    voucher_id = Column(UUID(as_uuid=True), ForeignKey("vouchers.voucher_id", ondelete="CASCADE"), nullable=False)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    stock_item_name = Column(String(255), nullable=False, index=True)
    quantity = Column(Numeric(15, 4), nullable=False)
    rate = Column(Numeric(15, 4), nullable=False)
    amount = Column(Numeric(15, 4), nullable=False)
    uom = Column(String(50), nullable=True)
    tally_fields = Column(JSONB, nullable=True)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
