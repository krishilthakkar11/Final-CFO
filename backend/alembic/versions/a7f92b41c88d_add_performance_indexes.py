"""add_performance_indexes

Revision ID: a7f92b41c88d
Revises: e2959e2aac25
Create Date: 2026-07-26 22:33:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a7f92b41c88d'
down_revision: Union[str, Sequence[str], None] = '503500c62ff2'

branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('idx_ledger_entries_company_id', 'ledger_entries', ['company_id'], unique=False)
    op.create_index('idx_ledger_entries_voucher_id', 'ledger_entries', ['voucher_id'], unique=False)
    op.create_index('idx_ledger_entries_company_ledger', 'ledger_entries', ['company_id', 'ledger_name'], unique=False)
    op.create_index('idx_vouchers_company_date', 'vouchers', ['company_id', 'date'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('idx_vouchers_company_date', table_name='vouchers')
    op.drop_index('idx_ledger_entries_company_ledger', table_name='ledger_entries')
    op.drop_index('idx_ledger_entries_voucher_id', table_name='ledger_entries')
    op.drop_index('idx_ledger_entries_company_id', table_name='ledger_entries')
