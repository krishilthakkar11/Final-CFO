import sys
sys.path.append(r"c:\Users\krish\OneDrive\Desktop\Final-CFO\backend")
import datetime
from sqlalchemy.orm import Session
from app.core.db import SessionLocal
from app.models.company import Company
from app.services.analytics_service import analytics_service

# Load all models to avoid mapper dependency errors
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
from app.models.tally_log import TallyXmlLog

def main():
    # Default to 1-Apr-2023 to 31-Mar-2025
    from_date = datetime.date(2023, 4, 1)
    to_date = datetime.date(2025, 3, 31)

    # Allow custom dates via command line arguments (Format: YYYY-MM-DD)
    if len(sys.argv) >= 3:
        try:
            from_date = datetime.datetime.strptime(sys.argv[1], "%Y-%m-%d").date()
            to_date = datetime.datetime.strptime(sys.argv[2], "%Y-%m-%d").date()
        except ValueError:
            print("Invalid date format. Please use YYYY-MM-DD (e.g. 2023-04-01 2025-03-31)")
            return

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.name.like("%Multicore%")).first()
        if not company:
            print("Company 'Multicore Engineering' not found in database.")
            return
            
        company_id = str(company.company_id)
        print("==================================================")
        print(f"Verified Company: {company.name}")
        print(f"Verification Date Range: {from_date} to {to_date}")
        print("==================================================")

        # 1. Trading Details (P&L)
        trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
        print("\n=== 1. TRADING DETAILS (P&L) ===")
        print(f"Sales Accounts:       {trading['sales_accounts']:,.2f}")
        print(f"Purchase Accounts:    {trading['purchase_accounts']:,.2f}")
        print(f"Opening Stock:        {trading['opening_stock']:,.2f}")
        print(f"Closing Stock:        {trading['closing_stock']:,.2f}")
        print(f"Direct Incomes:       {trading['direct_incomes']:,.2f}")
        print(f"Direct Expenses:      {trading['direct_expenses']:,.2f}")
        print(f"Gross Profit:         {trading['gross_profit']:,.2f}")
        print(f"Net Profit:           {trading['net_profit']:,.2f}")
        print("--------------------------------------------------")

        # 2. Cash Flow
        cf = analytics_service.get_cash_flow(db, company_id, from_date, to_date)
        print("\n=== 2. CASH FLOW ===")
        print(f"Inflow:               {cf['inflow']:,.2f}")
        print(f"Outflow:              {cf['outflow']:,.2f}")
        print(f"Net Flow:             {cf['net_flow']:,.2f}")
        print("--------------------------------------------------")

        # 2.5 Assets & Liabilities
        al = analytics_service.get_assets_liabilities(db, company_id, to_date)
        print("\n=== 2.5 ASSETS & LIABILITIES ===")
        print(f"Current Assets (excl. Stock): {al['current_assets']:,.2f}")
        print(f"Stock-in-Hand:                {trading['closing_stock']:,.2f}")
        print(f"Total Current Assets (incl):  {al['current_assets'] + trading['closing_stock']:,.2f}")
        total_ca = al['current_assets'] + trading['closing_stock']
        total_cl = al['current_liabilities']
        working_capital = total_ca - total_cl
        print(f"Current Liabilities:          {total_cl:,.2f}")
        print(f"Working Capital:              {working_capital:,.2f}")
        print("--------------------------------------------------")

        # 3. Accounting Ratios
        ratios = analytics_service.get_accounting_ratios(db, company_id, from_date, to_date)
        print("\n=== 3. ACCOUNTING RATIOS ===")
        print(f"Current Ratio:        {ratios['current_ratio']}")
        print(f"Debt/Equity Ratio:    {ratios['debt_equity_ratio']}")
        print(f"Inventory Turnover:   {ratios['inventory_turnover']}")
        print(f"Receivable Days:      {ratios['receivable_days']}")
        print("==================================================")

    finally:
        db.close()

if __name__ == "__main__":
    main()
