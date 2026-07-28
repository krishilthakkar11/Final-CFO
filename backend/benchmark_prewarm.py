import time
import datetime
from app.models.user import User
from app.models.tally_log import TallyXmlLog
from app.models.audit_log import AuditLog
from app.core.db import SessionLocal
from app.core.cache import cfo_cache
from app.api.routers.drill_down import (
    get_balance_sheet,
    get_profit_loss_breakdown,
    get_cash_flow_breakdown,
    get_group_breakdown
)
from app.models.company import Company

cfo_cache.clear_all()
db = SessionLocal()
c = db.query(Company).filter(Company.name.ilike('%Daya%')).first()
u = db.query(User).first()
cid = str(c.company_id)
f = datetime.date(2025, 4, 1)
t = datetime.date(2026, 3, 31)

print("=== FORENSIC SUB-CALL TIMING FOR PREWARM ===")
t0 = time.time()

# 1. Balance Sheet
tb0 = time.time()
get_balance_sheet(company_id=cid, from_date=f, to_date=t, db=db, current_user=u)
tb1 = time.time()
print(f"1. Balance Sheet: {(tb1 - tb0) * 1000:.2f}ms")

# 2. Profit & Loss
tp0 = time.time()
get_profit_loss_breakdown(company_id=cid, from_date=f, to_date=t, db=db, current_user=u)
tp1 = time.time()
print(f"2. Profit & Loss Breakdown: {(tp1 - tp0) * 1000:.2f}ms")

# 3. Cash Flow Breakdown
tcf0 = time.time()
get_cash_flow_breakdown(company_id=cid, to_date=t, db=db, current_user=u, group_name=None, from_date=f)
tcf1 = time.time()
print(f"3. Cash Flow Breakdown: {(tcf1 - tcf0) * 1000:.2f}ms")

# 4. Individual Groups
groups = ['Current Assets', 'Current Liabilities', 'Sundry Debtors', 'Sundry Creditors', 'Cash-in-Hand', 'Bank Accounts']
for g in groups:
    tg0 = time.time()
    get_group_breakdown(company_id=cid, group_name=g, to_date=t, db=db, current_user=u, from_date=f)
    tg1 = time.time()
    print(f"   Group Breakdown [{g}]: {(tg1 - tg0) * 1000:.2f}ms")

t_end = time.time()
print(f"=== TOTAL PREWARM TIME: {(t_end - t0) * 1000:.2f}ms ===")
db.close()
