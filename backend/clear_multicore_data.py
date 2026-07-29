import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import psycopg2
from app.core.config import settings

cid = 'a42004ca-c75a-41bb-983f-b85fa24c95a1'
name = 'Multicore Engineering'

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
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        for t in tables:
            cur.execute(f"DELETE FROM {t} WHERE company_id = %s", (cid,))
            print(f"  * Cleared {t}: {cur.rowcount} rows deleted.")
        conn.commit()
        print(f"[SUCCESS] {label} successfully wiped for {name}!")
    except Exception as e:
        print(f"[ERROR] Error wiping {label}: {e}")

print("\nFinished wiping process!")
