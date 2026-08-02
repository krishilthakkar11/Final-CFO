import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from sqlalchemy import create_engine, text

cid = '101ea7b3-ab2b-4d65-8a82-5dd30434ef46'
name = 'Kanha Business Centre (KBC)'

tables = [
    'stock_entries',
    'ledger_entries',
    'vouchers',
    'stock_items',
    'stock_groups',
    'units',
    'currencies',
    'voucher_types',
    'ledgers',
    'groups'
]

for label, db_url in [('Cloud DB', settings.DATABASE_URL), ('Local DB', settings.LOCAL_DATABASE_URL)]:
    print(f"\n--- Wiping {name} on {label} ---")
    try:
        engine = create_engine(db_url, isolation_level="AUTOCOMMIT")
        with engine.connect() as conn:
            for t in tables:
                res = conn.execute(text(f"DELETE FROM {t} WHERE company_id = :cid"), {"cid": cid})
                print(f"  * Cleared {t}: {res.rowcount} rows deleted.")
            print(f"[SUCCESS] {label} successfully wiped for {name}!")
    except Exception as e:
        print(f"[ERROR] Error wiping {label}: {e}")

print("\nFinished wiping process!")
