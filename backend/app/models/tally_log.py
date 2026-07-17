from sqlalchemy import Column, String, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import datetime
from app.core.db import Base

class TallyXmlLog(Base):
    __tablename__ = "tally_xml_logs"

    log_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.company_id", ondelete="CASCADE"), nullable=False)
    payload_type = Column(String(50), nullable=False)  # 'vouchers', 'ledgers', 'groups'
    raw_xml = Column(Text, nullable=False)
    status = Column(String(50), default="pending")  # 'pending', 'parsed', 'failed'
    error_message = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Relationships
    company = relationship("Company", back_populates="logs")
