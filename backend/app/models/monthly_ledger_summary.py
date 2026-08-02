from sqlalchemy import Column, String, Date, DateTime, Numeric, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
import uuid
import datetime
from app.core.db import Base

class MonthlyLedgerSummary(Base):
    __tablename__ = "monthly_ledger_summary"
    __table_args__ = (
        UniqueConstraint('company_id', 'ledger_name', 'year_month', name='uq_company_ledger_month'),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    ledger_name = Column(String(255), nullable=False)
    year_month = Column(Date, nullable=False)
    total_debit = Column(Numeric(15, 2), nullable=False, default=0.0)
    total_credit = Column(Numeric(15, 2), nullable=False, default=0.0)
    voucher_count = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
