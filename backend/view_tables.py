import os
import sys

# Add parent directory to path so app imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.models.company import Company
from app.models.tally_log import TallyXmlLog
from app.models.group import Group
from app.models.ledger import Ledger
from app.models.stock_group import StockGroup
from app.models.stock_item import StockItem
from app.models.unit import Unit
from app.models.currency import Currency
from app.models.voucher_type import VoucherType

def view_tables():
    db = SessionLocal()
    try:
        print("\n--- COMPANIES TABLE ---")
        companies = db.query(Company).all()
        if not companies:
            print("No records found.")
        for comp in companies:
            print(f"ID: {comp.company_id} | Name: {comp.name} | Start: {comp.start_date.date()} | Sync: {comp.last_sync_time}")
            print(f"  +-- Capabilities: GST={comp.has_gst}, Stock={comp.has_stock}, CostCentre={comp.has_cost_centre}, BillWise={comp.has_bill_wise}")
            
            # Print counts of all master records
            g_count = db.query(Group).filter(Group.company_id == comp.company_id).count()
            l_count = db.query(Ledger).filter(Ledger.company_id == comp.company_id).count()
            sg_count = db.query(StockGroup).filter(StockGroup.company_id == comp.company_id).count()
            si_count = db.query(StockItem).filter(StockItem.company_id == comp.company_id).count()
            u_count = db.query(Unit).filter(Unit.company_id == comp.company_id).count()
            c_count = db.query(Currency).filter(Currency.company_id == comp.company_id).count()
            vt_count = db.query(VoucherType).filter(VoucherType.company_id == comp.company_id).count()
            
            print(f"  +-- Master Records: Groups={g_count}, Ledgers={l_count}, Stock Groups={sg_count}, Stock Items={si_count}, Units={u_count}, Currencies={c_count}, Voucher Types={vt_count}")

        print("\n--- TALLY XML LOGS TABLE ---")
        logs = db.query(TallyXmlLog).all()
        if not logs:
            print("No records found.")
        for log in logs:
            print(f"Log ID: {log.log_id} | Company ID: {log.company_id} | Type: {log.payload_type} | Status: {log.status}")

        print("")
    except Exception as e:
        print(f"Error querying database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    view_tables()
