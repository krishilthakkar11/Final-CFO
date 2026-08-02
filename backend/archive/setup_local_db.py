import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from app.core.config import settings
from app.core.db import Base
import app.models
from app.models.company import Company
from app.models.monthly_ledger_summary import MonthlyLedgerSummary

def setup_local_db():
    print("Setting up schema & indexes on Local DB...")
    engine = create_engine(settings.LOCAL_DATABASE_URL)
    
    # 1. Create tables
    Base.metadata.create_all(bind=engine)
    print("  [OK] Tables created/verified")
    
    # 2. Create expression & composite indexes
    with engine.connect() as conn:
        trans = conn.begin()
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_vouchers_company_alterid ON vouchers (company_id, (CAST(tally_fields->>'ALTERID' AS INTEGER)))"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_stock_entries_company_item ON stock_entries (company_id, stock_item_name)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_stock_entries_voucher_id ON stock_entries (voucher_id)"))
        trans.commit()
    print("  [OK] Performance indexes created/verified")

if __name__ == "__main__":
    setup_local_db()
