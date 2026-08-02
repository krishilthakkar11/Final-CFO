import os
import sys
import datetime
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.services.analytics_service import analytics_service

# Import all models to ensure SQLAlchemy mappers initialize correctly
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

def verify_all_companies():
    db = SessionLocal()
    try:
        companies = db.query(Company).all()
        if not companies:
            print("No companies found in database. Run sync first!")
            return
            
        print(f"Found {len(companies)} companies in database:\n")
        
        for comp in companies:
            print("=" * 80)
            print(f"COMPANY: {comp.name}")
            print(f"ID:      {comp.company_id}")
            print("=" * 80)
            
            # Find date range of vouchers for this company
            date_range = db.query(
                text("MIN(date)"), text("MAX(date)")
            ).select_from(Voucher).filter(Voucher.company_id == comp.company_id).first()
            
            min_date, max_date = date_range
            if not min_date or not max_date:
                print("No voucher data found for this company.")
                continue
                
            print(f"Voucher Date Range in DB: {min_date} to {max_date}")
            
            # Let's set target dates for ratio/trading checking
            # We'll use the voucher range bounds
            from_date = min_date
            to_date = max_date
            
            print(f"Running calculations for period: {from_date} to {to_date}\n")
            
            # 1. Trading Details
            print("--- 1. TRADING & PROFIT/LOSS DETAILS ---")
            trading = analytics_service.get_trading_details(db, comp.company_id, from_date, to_date)
            print(f"  Sales Accounts:    {trading['sales_accounts']:,.2f}")
            print(f"  Purchase Accounts: {trading['purchase_accounts']:,.2f}")
            print(f"  Opening Stock:     {trading['opening_stock']:,.2f}")
            print(f"  Closing Stock:     {trading['closing_stock']:,.2f}")
            print(f"  Gross Profit:      {trading['gross_profit']:,.2f}")
            print(f"  Net Profit:        {trading['net_profit']:,.2f}")
            print("-" * 50)
            
            # 2. Assets & Liabilities (evaluated as of to_date)
            print("--- 2. BALANCE SHEET SNAPSHOT DETAILS ---")
            assets_liab = analytics_service.get_assets_liabilities(db, comp.company_id, to_date, from_date)
            print(f"  Current Assets:      {assets_liab['current_assets']:,.2f} (includes Closing Stock)")
            print(f"  Current Liabilities: {assets_liab['current_liabilities']:,.2f}")
            print(f"  Cash-in-Hand:        {assets_liab['cash_in_hand']:,.2f}")
            print(f"  Bank Accounts:       {assets_liab['bank_accounts']:,.2f}")
            print(f"  Sundry Debtors:      {assets_liab['sundry_debtors']:,.2f}")
            print(f"  Sundry Creditors:    {assets_liab['sundry_creditors']:,.2f}")
            print("-" * 50)
            
            # 3. Ratios
            print("--- 3. KEY RATIOS ---")
            ratios = analytics_service.get_accounting_ratios(db, comp.company_id, from_date, to_date)
            print(f"  Current Ratio:      {ratios['current_ratio']} : 1")
            print(f"  Quick Ratio:        {ratios['quick_ratio']} : 1")
            print(f"  Debt/Equity Ratio:  {ratios['debt_equity_ratio']}")
            print(f"  Inventory Turnover: {ratios['inventory_turnover']}")
            print(f"  Receivable Days:    {ratios['receivable_days']} days")
            print("\n")
            
    except Exception as e:
        print(f"Error checking calculations: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    verify_all_companies()
