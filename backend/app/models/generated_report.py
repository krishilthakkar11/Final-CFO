from sqlalchemy import Column, String, DateTime, Float, Integer, Text, Date, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import datetime
from app.core.db import Base


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    # ─── Primary Key ──────────────────────────────────────────────────
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # ─── Report Identity ──────────────────────────────────────────────
    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.company_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    report_type = Column(
        String(50),
        nullable=False,
    )
    from_date = Column(Date, nullable=False)
    to_date = Column(Date, nullable=False)

    # ─── Report Content ───────────────────────────────────────────────
    report_data = Column(JSONB, nullable=True)
    llm_narrative = Column(Text, nullable=True)

    # ─── Status ───────────────────────────────────────────────────────
    status = Column(String(20), nullable=False, default="ready")

    # ─── Cache Invalidation ───────────────────────────────────────────
    sync_version = Column(DateTime(timezone=True), nullable=True)

    # ─── User Tracking ────────────────────────────────────────────────
    generated_by = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="SET NULL"),
        nullable=True,
    )

    # ─── LLM Metadata ─────────────────────────────────────────────────
    prompt_version = Column(String(20), nullable=True)
    model_name = Column(String(100), nullable=True)
    temperature = Column(Float, nullable=True)
    token_count = Column(Integer, nullable=True)
    generation_duration_ms = Column(Integer, nullable=True)
    prompt_text = Column(Text, nullable=True)

    # ─── Timestamps ───────────────────────────────────────────────────
    created_at = Column(
        DateTime(timezone=True),
        default=datetime.datetime.utcnow,
    )
