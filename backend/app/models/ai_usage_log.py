from sqlalchemy import Column, String, Float, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID
import uuid
import datetime
from app.core.db import Base


class AiUsageLog(Base):
    """
    Logs every AI agent call with token counts and calculated cost.
    Used to track cumulative spending against the configured AI_BUDGET_USD.
    """
    __tablename__ = "ai_usage_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name = Column(String(100), nullable=True)
    agent_type = Column(String(50), nullable=True)
    input_tokens = Column(Integer, nullable=False, default=0)
    output_tokens = Column(Integer, nullable=False, default=0)
    cost_usd = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), default=datetime.datetime.utcnow, nullable=False)
