import sys, datetime
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text
from app.services.analytics_service import AnalyticsService

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'
from_date = datetime.date(2025, 4, 1)
to_date = datetime.date(2026, 5, 1)

analytics_service = AnalyticsService()

# Let's inspect the components of get_trading_details
# Let's see what opening stock, closing stock, direct expenses, etc. are in the DB!
details = analytics_service.get_trading_details(db, cid, from_date, to_date)

print("DB get_trading_details response:")
for k, v in details.items():
    print(f"  {k}: {v}")

# Let's print individual direct expenses and direct incomes
de = analytics_service.get_group_balance(db, cid, "Direct Expenses", to_date)
di = analytics_service.get_group_balance(db, cid, "Direct Incomes", to_date)
print(f"  Direct Expenses balance up to to_date: {de}")
print(f"  Direct Incomes balance up to to_date: {di}")

# Let's see the stock items closing value
stock_val = analytics_service.get_stock_items_balance(db, cid, to_date)
print(f"  Dynamic Stock items balance: {stock_val}")

db.close()
