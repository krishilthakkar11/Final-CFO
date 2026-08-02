import datetime, sys
sys.path.insert(0, 'backend')
from app.core.db import SessionLocal
from app.services.analytics_service import analytics_service
from app.models.company import Company
from app.models.group import Group
from app.models.ledger import Ledger
from app.models.voucher import Voucher
from app.models.ledger_entry import LedgerEntry
from app.models.stock_entry import StockEntry
from app.models.stock_group import StockGroup
from app.models.stock_item import StockItem
from app.models.unit import Unit
from app.models.currency import Currency
from app.models.voucher_type import VoucherType
from app.models.tally_log import TallyXmlLog

db = SessionLocal()
co = db.query(Company).filter(Company.name.like('%Multicore%')).first()
cid = str(co.company_id)

print("=== Assets/Liabilities Verification (FY 24-25) ===")
r1 = analytics_service.get_assets_liabilities(
    db, cid, datetime.date(2025, 3, 31), datetime.date(2024, 4, 1)
)
print(f"Current Assets:     {r1['current_assets']:>14,.2f}  | Tally: 96,57,616.38")
print(f"Current Liabilities:{r1['current_liabilities']:>14,.2f}  | Tally: 61,56,296.07")
print(f"Sundry Debtors:     {r1['sundry_debtors']:>14,.2f}  | Tally: 86,71,243.80")
print(f"Cash-in-Hand:       {r1['cash_in_hand']:>14,.2f}  | Tally:     41,492.00")
print(f"Bank Accounts:      {r1['bank_accounts']:>14,.2f}  | Tally:     35,326.60")

print("\n=== Assets/Liabilities Verification (FY 21-24) ===")
r2 = analytics_service.get_assets_liabilities(
    db, cid, datetime.date(2024, 3, 31), datetime.date(2021, 4, 1)
)
print(f"Current Assets:     {r2['current_assets']:>14,.2f}  | Tally: 44,78,693.60")
print(f"Current Liabilities:{r2['current_liabilities']:>14,.2f}  | Tally: 14,37,165.50")

db.close()
