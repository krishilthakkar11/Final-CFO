"""add_ai_usage_log_table

Revision ID: f3a1b2c4d5e6
Revises: 1c0f08cac04c
Create Date: 2026-08-22 15:42:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'f3a1b2c4d5e6'
down_revision: Union[str, Sequence[str], None] = '1c0f08cac04c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create ai_usage_log table for tracking per-call LLM costs."""
    op.create_table(
        'ai_usage_log',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('model_name', sa.String(100), nullable=True),
        sa.Column('agent_type', sa.String(50), nullable=True),
        sa.Column('input_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('output_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('cost_usd', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )
    # Index for fast time-range aggregation queries
    op.create_index('ix_ai_usage_log_created_at', 'ai_usage_log', ['created_at'])


def downgrade() -> None:
    """Drop ai_usage_log table."""
    op.drop_index('ix_ai_usage_log_created_at', table_name='ai_usage_log')
    op.drop_table('ai_usage_log')
