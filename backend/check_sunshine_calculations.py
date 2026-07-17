import sys
import os
import datetime
import argparse

# Add parent directory to path to ensure imports work from any folder
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.models.company import Company
from app.models.ledger import Ledger
from app.models.voucher import Voucher
from app.models.tally_log import TallyXmlLog
from app.services.analytics_service import analytics_service
from sqlalchemy import text

def run_check(from_date_str=None, to_date_str=None):
    db = SessionLocal()
    try:
        company_id = "eec25a1c-2c71-4b71-becd-643f45025388"
        
        # Verify the company exists
        company = db.query(Company).filter(Company.company_id == company_id).first()
        if not company:
            print(f"Error: Company 'Sunshine Developers' (ID: {company_id}) not found in database.")
            return

        # Query voucher range
        min_date = db.execute(
            text("SELECT MIN(date) FROM vouchers WHERE company_id = :company_id"),
            {"company_id": company_id}
        ).scalar()
        max_date = db.execute(
            text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
            {"company_id": company_id}
        ).scalar()
        
        if not min_date or not max_date:
            print("No vouchers found in the database for Sunshine Developers.")
            return
            
        # Parse or default the dates
        if from_date_str:
            from_date = datetime.datetime.strptime(from_date_str, "%Y-%m-%d").date()
        else:
            fy_start_year = min_date.year if min_date.month >= 4 else min_date.year - 1
            from_date = datetime.date(fy_start_year, 4, 1)
            
        if to_date_str:
            to_date = datetime.datetime.strptime(to_date_str, "%Y-%m-%d").date()
        else:
            to_date = max_date

        print("=" * 60)
        print("               FINANCIAL VERIFICATION REPORT")
        print("=" * 60)
        print(f"Company Name:  {company.name}")
        print(f"Company ID:    {company.company_id}")
        print(f"Report Period: {from_date.strftime('%d-%b-%Y')} to {to_date.strftime('%d-%b-%Y')}")
        print(f"Sync Range:    {min_date.strftime('%d-%b-%Y')} to {max_date.strftime('%d-%b-%Y')}")
        print("=" * 60)
        
        # Calculate Trading Details (P&L)
        trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
        
        # Calculate Assets & Liabilities
        assets_liab = analytics_service.get_assets_liabilities(db, company_id, to_date, from_date)
        
        # Print Profit & Loss Details
        print("\n[PROFIT & LOSS STATEMENT]")
        print("-" * 60)
        print(f"  Sales Accounts:            Rs. {trading['sales_accounts']:>18,.2f}")
        print(f"  Purchase Accounts:         Rs. {trading['purchase_accounts']:>18,.2f}")
        print(f"  Gross Profit:              Rs. {trading['gross_profit']:>18,.2f}")
        print(f"  Net Profit/Loss:           Rs. {trading['net_profit']:>18,.2f}")
        
        # Print Balance Sheet Details
        print("\n[BALANCE SHEET DETAILS]")
        print("-" * 60)
        print(f"  Current Assets:            Rs. {assets_liab['current_assets']:>18,.2f}")
        print(f"  Current Liabilities:       Rs. {assets_liab['current_liabilities']:>18,.2f}")
        print(f"  Sundry Debtors:            Rs. {assets_liab['sundry_debtors']:>18,.2f}")
        print(f"  Sundry Creditors:          Rs. {assets_liab['sundry_creditors']:>18,.2f}")
        print(f"  Cash in Hand:              Rs. {assets_liab['cash_in_hand']:>18,.2f}")
        print(f"  Bank Accounts:             Rs. {assets_liab['bank_accounts']:>18,.2f}")
        print("=" * 60)

    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify financial calculations for Sunshine Developers.")
    parser.add_argument("--from-date", help="Start date (YYYY-MM-DD)", default=None)
    parser.add_argument("--to-date", help="End date (YYYY-MM-DD)", default=None)
    args = parser.parse_args()
    
    run_check(args.from_date, args.to_date)
