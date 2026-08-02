import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models.tally_log import TallyXmlLog
from app.models.audit_log import AuditLog
from app.models.user import User
from app.models.company import Company
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()

companies = db.query(Company).filter(Company.name.ilike('%Orbit%')).all()

print(f"Found {len(companies)} matching company entries for Orbit Exim:\n")

for c in companies:
    cid = str(c.company_id)
    v_cnt = db.execute(text("SELECT COUNT(*) FROM vouchers WHERE company_id = :cid"), {"cid": cid}).scalar()
    l_cnt = db.execute(text("SELECT COUNT(*) FROM ledgers WHERE company_id = :cid"), {"cid": cid}).scalar()
    le_cnt = db.execute(text("SELECT COUNT(*) FROM ledger_entries WHERE company_id = :cid"), {"cid": cid}).scalar()
    g_cnt = db.execute(text("SELECT COUNT(*) FROM groups WHERE company_id = :cid"), {"cid": cid}).scalar()
    st_cnt = db.execute(text("SELECT COUNT(*) FROM stock_items WHERE company_id = :cid"), {"cid": cid}).scalar()
    
    print(f"Company Name: {c.name}")
    print(f"ID: {cid}")
    print(f"Last Sync Time: {c.last_sync_time}")
    print(f"  - Total Vouchers: {v_cnt:,}")
    print(f"  - Total Ledgers: {l_cnt:,}")
    print(f"  - Total Ledger Entries (LEDs): {le_cnt:,}")
    print(f"  - Total Groups: {g_cnt:,}")
    print(f"  - Total Stock Items: {st_cnt:,}")
    print("-" * 50)
