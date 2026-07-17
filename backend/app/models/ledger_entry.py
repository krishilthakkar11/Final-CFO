from sqlalchemy import Column, String, DateTime, Numeric, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base

class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    ledger_entry_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    voucher_id = Column(UUID(as_uuid=True), ForeignKey("vouchers.voucher_id", ondelete="CASCADE"), nullable=False)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    ledger_name = Column(String(255), nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    is_debit = Column(Boolean, nullable=False, index=True)  # True = Debit (Dr), False = Credit (Cr)
    tally_fields = Column(JSONB, nullable=True)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
