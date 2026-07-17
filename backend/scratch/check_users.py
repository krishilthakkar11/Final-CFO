from app.core.db import SessionLocal
from app.models.user import User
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
from app.models.audit_log import AuditLog

def check():
    db = SessionLocal()
    try:
        users = db.query(User).all()
        print("Total users in database:", len(users))
        for u in users:
            print(f"- Username: {u.username}, Email: {u.email}, Role: {u.role}, Active: {u.is_active}")
    except Exception as e:
        print("Error querying users:", e)
    finally:
        db.close()

if __name__ == "__main__":
    check()
