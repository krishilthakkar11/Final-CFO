import os
import sys
import datetime
from decimal import Decimal

sys.path.append(r"c:\Users\krish\OneDrive\Desktop\Final-CFO\backend")

from app.core.db import SessionLocal
from app.services.analytics_service import analytics_service
from app.models.company import Company
from app.models.tally_log import TallyXmlLog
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

def format_lakhs(val: float) -> str:
    # 1 Lakh = 100,000
    lakhs = val / 100000.0
    return f"{lakhs:,.2f} Lakhs"

def verify():
    db = SessionLocal()
    try:
        # Multicore Engineering Company ID
        company = db.query(Company).filter(Company.name.like("%Multicore%")).first()
        if not company:
            print("Error: Multicore Engineering company not found in database!")
            return
            
        company_id = str(company.company_id)
        print(f"Verified Company: {company.name} ({company_id})")

        # Date range matching the dashboard screenshot: 1-Apr-19 to 30-May-26
        from_date = datetime.date(2024, 4, 1)
        to_date = datetime.date(2025, 3, 31)

        print(f"Verification Date Range: {from_date} to {to_date}\n")

        # 1. Trading Details
        print("=== 1. TRADING DETAILS ===")
        trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
        print(f"Sales Accounts:       Computed = {trading['sales_accounts']:,.2f} | Tally Target = 4,73,65,115.60")
        print(f"Purchase Accounts:    Computed = {trading['purchase_accounts']:,.2f} | Tally Target = 3,98,86,884.50")
        print(f"Gross Profit:         Computed = {trading['gross_profit']:,.2f} | Tally Target = 56,43,100.73")
        print(f"Net Profit:           Computed = {trading['net_profit']:,.2f} | Tally Target = 36,30,117.52")
        print(f"Opening Stock:        Computed = {trading['opening_stock']:,.2f}")
        print(f"Closing Stock:        Computed = {trading['closing_stock']:,.2f}")
        print("-" * 50)

        # 2. Cash / Bank Balances
        print("=== 2. CASH / BANK BALANCES ===")
        assets_liab = analytics_service.get_assets_liabilities(db, company_id, to_date)
        print(f"Cash-in-Hand:         Computed = {assets_liab['cash_in_hand']:,.2f} | Tally Target = 4,933.00")
        print(f"Bank Accounts:        Computed = {assets_liab['bank_accounts']:,.2f} | Tally Target = 25,681.22")
        print("-" * 50)

        # 3. Assets & Liabilities
        print("=== 3. ASSETS & LIABILITIES ===")
        print(f"Current Assets:       Computed = {assets_liab['current_assets']:,.2f} | Tally Target = 62,14,907.77")
        print(f"Current Liabilities:  Computed = {assets_liab['current_liabilities']:,.2f} | Tally Target = 39,64,535.54")
        print("-" * 50)

        # 4. Cash Flow
        print("=== 4. CASH FLOW ===")
        cf = analytics_service.get_cash_flow(db, company_id, from_date, to_date)
        print(f"Inflow:               Computed = {cf['inflow']:,.2f} | Tally Target = 6,10,74,407.72")
        print(f"Outflow:              Computed = {cf['outflow']:,.2f} | Tally Target = 6,33,91,331.10")
        print(f"Nett Flow:            Computed = {cf['net_flow']:,.2f} | Tally Target = -23,16,923.38")
        print("-" * 50)

        # 5. Ratios
        print("=== 5. ACCOUNTING RATIOS ===")
        ratios = analytics_service.get_accounting_ratios(db, company_id, from_date, to_date)
        print(f"Current Ratio:        Computed = {ratios['current_ratio']} | Tally Target = 1.57 (approx CA/CL)")
        print(f"Debt/Equity Ratio:    Computed = {ratios['debt_equity_ratio']} | Tally Target = 1.68 : 1")
        print(f"Inventory Turnover:   Computed = {ratios['inventory_turnover']} | Tally Target = 33.70")
        print(f"Receivable Days:      Computed = {ratios['receivable_days']} | Tally Target = 202.01 days")
        print("-" * 50)

    finally:
        db.close()

if __name__ == "__main__":
    verify()
