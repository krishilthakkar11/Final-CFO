from app.core.db import SessionLocal
from app.models.user import User

# Load all database models to satisfy registry mapper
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

def promote(username_or_email: str):
    db = SessionLocal()
    try:
        user = db.query(User).filter(
            (User.username == username_or_email) | (User.email == username_or_email)
        ).first()
        
        if not user:
            print(f"Error: User '{username_or_email}' not found in the database.")
            return
            
        user.is_super_admin = True
        user.role = "admin" # Ensure they are an admin
        db.commit()
        print(f"SUCCESS: Promoted user '{user.username}' ({user.email}) to Main Admin (Super-Admin)!")
    except Exception as e:
        db.rollback()
        print("Error promoting user:", e)
    finally:
        db.close()

if __name__ == "__main__":
    import sys
    target = "Krishil"
    if len(sys.argv) > 1:
        target = sys.argv[1]
    promote(target)
