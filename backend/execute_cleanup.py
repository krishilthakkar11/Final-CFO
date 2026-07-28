"""
Execute tally_fields cleanup in batches (to avoid Supabase connection timeouts) and then run VACUUM FULL.
"""
import sys
import os
import time
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.dirname(__file__))
from app.core.config import settings

def clean_database(db_url, db_name):
    print(f"\n{'='*80}")
    print(f"  CLEANING DATABASE (BATCHED): {db_name}")
    print(f"{'='*80}")
    
    engine = create_engine(db_url, pool_pre_ping=True, isolation_level="AUTOCOMMIT")
    
    with engine.connect() as conn:
        # Step 1: Batch UPDATE vouchers
        print("\n1. Nulling out tally_fields in vouchers (in batches of 25,000)...")
        total_v = 0
        while True:
            res = conn.execute(text("""
                UPDATE vouchers 
                SET tally_fields = NULL 
                WHERE voucher_id IN (
                    SELECT voucher_id FROM vouchers WHERE tally_fields IS NOT NULL LIMIT 25000
                );
            """))
            rc = res.rowcount
            total_v += rc
            print(f"   Updated batch of {rc} vouchers (total: {total_v})...")
            if rc == 0:
                break

        # Step 2: Batch UPDATE ledger_entries
        print("\n2. Nulling out tally_fields in ledger_entries (in batches of 25,000)...")
        total_le = 0
        while True:
            res = conn.execute(text("""
                UPDATE ledger_entries 
                SET tally_fields = NULL 
                WHERE ledger_entry_id IN (
                    SELECT ledger_entry_id FROM ledger_entries WHERE tally_fields IS NOT NULL LIMIT 25000
                );
            """))
            rc = res.rowcount
            total_le += rc
            print(f"   Updated batch of {rc} ledger entries (total: {total_le})...")
            if rc == 0:
                break

        # Step 3: Batch UPDATE stock_entries
        print("\n3. Nulling out tally_fields in stock_entries (in batches of 25,000)...")
        total_se = 0
        while True:
            res = conn.execute(text("""
                UPDATE stock_entries 
                SET tally_fields = NULL 
                WHERE stock_entry_id IN (
                    SELECT stock_entry_id FROM stock_entries WHERE tally_fields IS NOT NULL LIMIT 25000
                );
            """))
            rc = res.rowcount
            total_se += rc
            print(f"   Updated batch of {rc} stock entries (total: {total_se})...")
            if rc == 0:
                break

        # Step 4: Run VACUUM FULL to reclaim disk space
        print("\n4. Running VACUUM FULL on vouchers...")
        t0 = time.time()
        conn.execute(text("VACUUM FULL vouchers;"))
        print(f"   Done in {time.time() - t0:.2f} seconds.")

        print("\n5. Running VACUUM FULL on ledger_entries...")
        t0 = time.time()
        conn.execute(text("VACUUM FULL ledger_entries;"))
        print(f"   Done in {time.time() - t0:.2f} seconds.")

        print("\n6. Running VACUUM FULL on stock_entries...")
        t0 = time.time()
        conn.execute(text("VACUUM FULL stock_entries;"))
        print(f"   Done in {time.time() - t0:.2f} seconds.")

        # Step 5: Final Database Size
        print("\n7. Checking final database size...")
        r = conn.execute(text("SELECT pg_size_pretty(pg_database_size(current_database()));"))
        total_size = r.scalar()
        print(f"   🎉 FINAL DATABASE SIZE: {total_size}")

if __name__ == "__main__":
    clean_database(settings.DATABASE_URL, "Supabase Cloud Database")
    
    if hasattr(settings, "LOCAL_DATABASE_URL") and settings.LOCAL_DATABASE_URL:
        try:
            clean_database(settings.LOCAL_DATABASE_URL, "Local PostgreSQL Database")
        except Exception as e:
            print(f"\nNote on Local DB: {e}")
