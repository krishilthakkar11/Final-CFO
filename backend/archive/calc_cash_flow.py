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

def calc_cash_flow():
    db = SessionLocal()
    try:
        company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447" # Aamrapali Jewellers
        from_date = datetime.date(2025, 4, 1)
        to_date = datetime.date(2026, 7, 2)

        res = analytics_service.get_cash_flow(db, company_id, from_date, to_date)

        print("\n==============================================")
        print(f" CASH FLOW STATEMENT: Aamrapali Jewellers (2025-26)")
        print(f" Period: {from_date.strftime('%d-%b-%Y')} to {to_date.strftime('%d-%b-%Y')}")
        print("==============================================")
        print(f"  Total Cash & Bank Inflow  : Rs. {res.get('inflow', 0):>15,.2f}")
        print(f"  Total Cash & Bank Outflow : Rs. {res.get('outflow', 0):>15,.2f}")
        print(f"  --------------------------------------------")
        print(f"  NET CASH FLOW            : Rs. {res.get('net_flow', 0):>15,.2f}")
        print("==============================================\n")

    finally:
        db.close()

if __name__ == "__main__":
    calc_cash_flow()
