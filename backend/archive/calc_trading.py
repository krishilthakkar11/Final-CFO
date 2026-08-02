import os
import sys
import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.models.tally_log import TallyXmlLog
from app.models.company import Company
from app.models.ledger import Ledger
from app.models.group import Group
from app.services.analytics_service import analytics_service

def calc_trading():
    db = SessionLocal()
    try:
        company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447" # Aamrapali Jewellers
        from_date = datetime.date(2025, 4, 1)
        to_date = datetime.date(2026, 7, 2)

        res = analytics_service.get_trading_details(db, company_id, from_date, to_date)

        print("\n==============================================")
        print(f" TRADING & P&L STATEMENT: Aamrapali Jewellers")
        print(f" Period: {from_date.strftime('%d-%b-%Y')} to {to_date.strftime('%d-%b-%Y')}")
        print("==============================================")
        print(f"  Sales Accounts          : Rs. {res.get('sales_accounts', 0):>15,.2f}")
        print(f"  Purchase Accounts       : Rs. {res.get('purchase_accounts', 0):>15,.2f}")
        print(f"  Direct Expenses         : Rs. {res.get('direct_expenses', 0):>15,.2f}")
        print(f"  Direct Incomes          : Rs. {res.get('direct_incomes', 0):>15,.2f}")
        print(f"  Opening Stock           : Rs. {res.get('opening_stock', 0):>15,.2f}")
        print(f"  Closing Stock           : Rs. {res.get('closing_stock', 0):>15,.2f}")
        print(f"  --------------------------------------------")
        print(f"  GROSS PROFIT            : Rs. {res.get('gross_profit', 0):>15,.2f}")
        print(f"  ============================================")
        print(f"  Indirect Expenses       : Rs. {res.get('indirect_expenses', 0):>15,.2f}")
        print(f"  Indirect Incomes        : Rs. {res.get('indirect_incomes', 0):>15,.2f}")
        print(f"  --------------------------------------------")
        print(f"  NET PROFIT              : Rs. {res.get('net_profit', 0):>15,.2f}")
        print("==============================================\n")

    finally:
        db.close()

if __name__ == "__main__":
    calc_trading()
