import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import psycopg2
from app.core.config import settings

cid = 'fb1c8ad2-38e4-4c1f-9317-8d1b55110234'
name = 'Orbit Exim  (2023-25)'

for label, db_url in [('Cloud DB', settings.DATABASE_URL), ('Local DB', settings.LOCAL_DATABASE_URL)]:
    print(f"\n--- Fast Wiping {name} on {label} ---")
    try:
        conn = psycopg2.connect(db_url)
        conn.autocommit = True
        cur = conn.cursor()
        
        # 1. Delete ledger_entries and stock_entries by company_id
        cur.execute("DELETE FROM ledger_entries WHERE company_id = %s", (cid,))
        print(f"  * Deleted ledger_entries: {cur.rowcount}")
        
        cur.execute("DELETE FROM stock_entries WHERE company_id = %s", (cid,))
        print(f"  * Deleted stock_entries: {cur.rowcount}")
        
        cur.execute("DELETE FROM vouchers WHERE company_id = %s", (cid,))
        print(f"  * Deleted vouchers: {cur.rowcount}")
        
        cur.execute("DELETE FROM stock_items WHERE company_id = %s", (cid,))
        cur.execute("DELETE FROM stock_groups WHERE company_id = %s", (cid,))
        cur.execute("DELETE FROM units WHERE company_id = %s", (cid,))
        cur.execute("DELETE FROM currencies WHERE company_id = %s", (cid,))
        cur.execute("DELETE FROM voucher_types WHERE company_id = %s", (cid,))
        cur.execute("DELETE FROM ledgers WHERE company_id = %s", (cid,))
        cur.execute("DELETE FROM groups WHERE company_id = %s", (cid,))
        print(f"[SUCCESS] Wiped {label} for {name}!")
    except Exception as e:
        print(f"[ERROR] {label} wipe error: {e}")

print("\nAll done!")
