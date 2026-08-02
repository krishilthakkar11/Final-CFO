import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from app.core.config import settings

def truncate_cloud_data():
    """Truncate ALL company data from Cloud DB only. Table structure is preserved."""
    
    print("=== TRUNCATING ALL COMPANY DATA FROM CLOUD DB ONLY ===")
    print("(Table structure, indexes, and constraints will be preserved)\n")
    
    db_url = settings.DATABASE_URL
    if not db_url:
        print("Cloud DB URL not set. Aborting.")
        return

    try:
        engine = create_engine(db_url)
        with engine.connect() as conn:
            trans = conn.begin()
            
            # TRUNCATE with CASCADE handles foreign key dependencies automatically
            # Order: child tables first, then parent tables
            tables_to_truncate = [
                "tally_xml_logs",
                "stock_entries",
                "ledger_entries",
                "vouchers",
                "voucher_types",
                "stock_items",
                "stock_groups",
                "units",
                "currencies",
                "ledgers",
                "groups",
                "companies",
            ]
            
            for table in tables_to_truncate:
                try:
                    result = conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    conn.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
                    print(f"  [OK] Truncated {table}: {count} rows removed")
                except Exception as e:
                    print(f"  [SKIP] Skipping {table}: {e}")
            
            trans.commit()
            print(f"\n[DONE] Cloud DB truncation complete! All company data wiped.")
            print(f"   Table structure, indexes, and constraints are intact.")
            print(f"   Users and system tables are untouched.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    truncate_cloud_data()
