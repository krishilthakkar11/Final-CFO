import sys, datetime
sys.path.append('backend')
from app.core.db import SessionLocal
from app.services.analytics_service import analytics_service

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'
from_date = datetime.date(2025, 4, 1)
to_date = datetime.date(2026, 5, 1)

res = analytics_service.get_cash_flow(db, cid, from_date, to_date)
print("New Cash Flow Totals:")
print(f"  Inflow:  {res['inflow']:.2f}")
print(f"  Outflow: {res['outflow']:.2f}")
print(f"  Net:     {res['net_flow']:.2f}")

db.close()
