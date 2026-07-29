import sys
import os
import datetime
import traceback

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models.tally_log import TallyXmlLog
from app.models.audit_log import AuditLog
from app.models.user import User
from app.core.db import SessionLocal
from app.api.routers.drill_down import get_balance_sheet, get_profit_loss_breakdown, get_cash_flow_breakdown

db = SessionLocal()
cid = '5265fde9-1f97-4f19-9c0e-4e242d4155e4'
f = datetime.date(2025, 4, 1)
t = datetime.date(2026, 3, 31)

# Get admin user for testing
admin_user = db.query(User).first()

print("=== 1. TESTING GET_BALANCE_SHEET ===")
try:
    bs = get_balance_sheet(company_id=cid, from_date=f, to_date=t, db=db, current_user=admin_user)
    print("Balance Sheet SUCCESS!")
except Exception as e:
    print("Balance Sheet FAILED WITH ERROR:")
    traceback.print_exc()

print("\n=== 2. TESTING GET_PROFIT_LOSS_BREAKDOWN ===")
try:
    pl = get_profit_loss_breakdown(company_id=cid, from_date=f, to_date=t, db=db, current_user=admin_user)
    print("P&L Breakdown SUCCESS!")
except Exception as e:
    print("P&L Breakdown FAILED WITH ERROR:")
    traceback.print_exc()

print("\n=== 3. TESTING GET_CASH_FLOW_BREAKDOWN ===")
try:
    cf = get_cash_flow_breakdown(company_id=cid, group_name=None, from_date=f, to_date=t, db=db, current_user=admin_user)
    print("Cash Flow Breakdown SUCCESS!")
except Exception as e:
    print("Cash Flow Breakdown FAILED WITH ERROR:")
    traceback.print_exc()
