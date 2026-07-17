import sys
import os

# Add backend to path so we can import models
sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))

from app.core.db import SessionLocal
from app.models.company import Company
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

def run():
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.name.like("%Multicore%")).first()
        if not company:
            print("Company 'Multicore Engineering' not found in database.")
            return
            
        company_id = company.company_id
        
        print("=========================================")
        print(f"DATABASE METRICS FOR COMPANY: {company.name}")
        print("=========================================")
        print(f" - Active Groups:          {db.query(Group).filter(Group.company_id == company_id, Group.is_deleted == False).count()}")
        print(f" - Active Ledgers:         {db.query(Ledger).filter(Ledger.company_id == company_id, Ledger.is_deleted == False).count()}")
        print(f" - Active Stock Groups:    {db.query(StockGroup).filter(StockGroup.company_id == company_id, StockGroup.is_deleted == False).count()}")
        print(f" - Active Stock Items:     {db.query(StockItem).filter(StockItem.company_id == company_id, StockItem.is_deleted == False).count()}")
        print(f" - Units of Measure:       {db.query(Unit).filter(Unit.company_id == company_id).count()}")
        print(f" - Currencies:             {db.query(Currency).filter(Currency.company_id == company_id).count()}")
        print(f" - Voucher Types:          {db.query(VoucherType).filter(VoucherType.company_id == company_id).count()}")
        print(f" - Total Vouchers:         {db.query(Voucher).filter(Voucher.company_id == company_id).count()}")
        print(f" - Total Ledger Entries:   {db.query(LedgerEntry).filter(LedgerEntry.company_id == company_id).count()}")
        print(f" - Total Stock Entries:    {db.query(StockEntry).filter(StockEntry.company_id == company_id).count()}")
        print("=========================================")
        
        
        
        from sqlalchemy import func
        v_breakdown = db.query(Voucher.voucher_type, func.count(Voucher.voucher_id)).filter(
            Voucher.company_id == company_id
        ).group_by(Voucher.voucher_type).all()
        
        print("Voucher Breakdown in Database:")
        for vt, count in sorted(v_breakdown, key=lambda x: x[1], reverse=True):
            print(f"   * {vt:<20}: {count}")
        print("=========================================")
        
    finally:
        db.close()

if __name__ == "__main__":
    run()
