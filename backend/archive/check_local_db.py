import sys, os
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.core.config import settings

engine = create_engine(settings.LOCAL_DATABASE_URL)
conn = engine.connect()

tables = ['companies','vouchers','ledger_entries','ledgers','stock_entries']
print("=== Local DB Row Counts ===")
for t in tables:
    count = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
    print(f"  {t}: {count} rows")

# Get a real company_id to use in EXPLAIN ANALYZE
row = conn.execute(text("SELECT company_id, name FROM companies LIMIT 1")).fetchone()
if row:
    print(f"\nSample company for testing: {row[1]} ({row[0]})")
    
    # Get a sample ledger name
    ledger = conn.execute(text("SELECT DISTINCT ledger_name FROM ledger_entries WHERE company_id = :cid LIMIT 1"), {"cid": str(row[0])}).fetchone()
    if ledger:
        print(f"Sample ledger name: {ledger[0]}")

conn.close()
