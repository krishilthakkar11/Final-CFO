from sqlalchemy import Column, String, Date, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base

class Voucher(Base):
    __tablename__ = "vouchers"
    __table_args__ = (
        UniqueConstraint('company_id', 'tally_guid', name='uix_company_tally_guid'),
    )

    voucher_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False)
    voucher_type = Column(String(100), nullable=False)
    voucher_number = Column(String(100), nullable=True)
    reference_number = Column(String(100), nullable=True)
    party_ledger_name = Column(String(255), nullable=True)
    narration = Column(String, nullable=True)
    tally_guid = Column(String(255), nullable=False, index=True)
    tally_fields = Column(JSONB, nullable=True)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
