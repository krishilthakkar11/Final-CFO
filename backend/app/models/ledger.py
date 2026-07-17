from sqlalchemy import Column, String, DateTime, Numeric, Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base

class Ledger(Base):
    __tablename__ = "ledgers"

    ledger_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    group_name = Column(String(255), nullable=False)
    opening_balance = Column(Numeric(15, 2), default=0.0)
    is_deemed_positive = Column(Boolean, default=True)  # True = Debit (Dr), False = Credit (Cr)
    tally_fields = Column(JSONB, nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Ensure unique ledger name per company
    __table_args__ = (
        UniqueConstraint('company_id', 'name', name='uq_company_ledger_name'),
    )
