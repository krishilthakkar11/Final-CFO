"""add_indexes_and_monthly_summary

Revision ID: d5e8f901a234
Revises: b8e9f012c345
Create Date: 2026-08-02 00:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd5e8f901a234'
down_revision: Union[str, Sequence[str], None] = 'b8e9f012c345'

branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Performance Indexes
    op.create_index(
        'idx_vouchers_company_alterid',
        'vouchers',
        ['company_id', sa.text("(CAST(tally_fields->>'ALTERID' AS INTEGER))")],
        unique=False
    )
    op.create_index(
        'idx_stock_entries_company_item',
        'stock_entries',
        ['company_id', 'stock_item_name'],
        unique=False
    )
    op.create_index(
        'idx_stock_entries_voucher_id',
        'stock_entries',
        ['voucher_id'],
        unique=False
    )

    # 2. Monthly Ledger Summary Table
    op.create_table(
        'monthly_ledger_summary',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('companies.company_id', ondelete='CASCADE'), nullable=False),
        sa.Column('ledger_name', sa.String(length=255), nullable=False),
        sa.Column('year_month', sa.Date(), nullable=False),
        sa.Column('total_debit', sa.Numeric(precision=15, scale=2), nullable=False, server_default='0.00'),
        sa.Column('total_credit', sa.Numeric(precision=15, scale=2), nullable=False, server_default='0.00'),
        sa.Column('voucher_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.UniqueConstraint('company_id', 'ledger_name', 'year_month', name='uq_company_ledger_month')
    )

    op.create_index(
        'idx_mls_company_month',
        'monthly_ledger_summary',
        ['company_id', 'year_month'],
        unique=False
    )
    op.create_index(
        'idx_mls_company_ledger_month',
        'monthly_ledger_summary',
        ['company_id', 'ledger_name', 'year_month'],
        unique=False
    )


def downgrade() -> None:
    op.drop_index('idx_mls_company_ledger_month', table_name='monthly_ledger_summary')
    op.drop_index('idx_mls_company_month', table_name='monthly_ledger_summary')
    op.drop_table('monthly_ledger_summary')
    op.drop_index('idx_stock_entries_voucher_id', table_name='stock_entries')
    op.drop_index('idx_stock_entries_company_item', table_name='stock_entries')
    op.drop_index('idx_vouchers_company_alterid', table_name='vouchers')
