import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

# Import all models to avoid SQLAlchemy mapper errors
from app.models.user import User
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
from app.models.audit_log import AuditLog

from app.core.db import SessionLocal

db = SessionLocal()
try:
    users = db.query(User).all()
    print("Found users:")
    for u in users:
        print(f"Username: {u.username} | Email: {u.email} | Role: {u.role} | Active: {u.is_active}")
finally:
    db.close()
