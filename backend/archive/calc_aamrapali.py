import os
import sys
import datetime
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.models.tally_log import TallyXmlLog
from app.models.company import Company
from app.models.user import User
from app.models.audit_log import AuditLog
from app.models.group import Group
from app.models.ledger import Ledger
from app.models.stock_group import StockGroup
from app.models.stock_item import StockItem
from app.models.unit import Unit
from app.models.currency import Currency
from app.models.voucher_type import VoucherType
from app.models.voucher import Voucher
from app.models.ledger_entry import LedgerEntry
from app.models.stock_entry import StockEntry
from app.services.analytics_service import analytics_service

def run_calc():
    db = SessionLocal()
    try:
        company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447" # Aamrapali Jewellers (2025-26)
        comp = db.execute(text("SELECT name FROM companies WHERE company_id = :cid"), {"cid": company_id}).fetchone()
        comp_name = comp[0] if comp else "Aamrapali Jewellers (2025-26)"

        max_date = datetime.date(2026, 7, 2)
        from_date = datetime.date(2025, 4, 1)

        print(f"Company: {comp_name}")
        print(f"Period: {from_date} to {max_date}")

        # Get Assets & Liabilities
        res = analytics_service.get_assets_liabilities(db, company_id, to_date=max_date, from_date=from_date)

        print("\n==============================================")
        print(f" FINANCIAL SNAPSHOT: {comp_name}")
        print(f" Period: {from_date.strftime('%d-%b-%Y')} to {max_date.strftime('%d-%b-%Y')}")
        print("==============================================")
        print(f"  Current Assets (excl Stock) : Rs. {res.get('current_assets', 0):>15,.2f}")
        print(f"  Stock-in-Hand               : Rs. {res.get('stock_in_hand', 0):>15,.2f}")
        print(f"  --------------------------------------------")
        total_curr_assets = res.get('current_assets', 0) + res.get('stock_in_hand', 0)
        print(f"  TOTAL CURRENT ASSETS        : Rs. {total_curr_assets:>15,.2f}")
        print(f"  ============================================")
        print(f"  Current Liabilities         : Rs. {res.get('current_liabilities', 0):>15,.2f}")
        print(f"  --------------------------------------------")
        print(f"  NET CURRENT POSITION        : Rs. {(total_curr_assets - res.get('current_liabilities', 0)):>15,.2f}")
        print(f"  ============================================")
        print(f"  Breakdown:")
        print(f"    - Cash-in-Hand            : Rs. {res.get('cash_in_hand', 0):>15,.2f}")
        print(f"    - Bank Accounts           : Rs. {res.get('bank_accounts', 0):>15,.2f}")
        print(f"    - Sundry Debtors          : Rs. {res.get('sundry_debtors', 0):>15,.2f}")
        print(f"    - Sundry Creditors        : Rs. {res.get('sundry_creditors', 0):>15,.2f}")
        print("==============================================\n")

    finally:
        db.close()

if __name__ == "__main__":
    run_calc()
