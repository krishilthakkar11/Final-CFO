import sys
import os
import sqlalchemy as sa
from sqlalchemy.orm import Session

# Add parent directory to path so app imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Database URLs
LOCAL_DB_URL = "postgresql://cfo_admin:cfo_secure_password123@localhost:5432/cfo_lens_v2"

# Read target from .env
from app.core.config import settings
TARGET_DB_URL = settings.DATABASE_URL

def migrate_table(table_name, src_engine, dest_engine):
    print(f"Migrating table '{table_name}'...")
    
    # Reflect tables
    metadata = sa.MetaData()
    src_table = sa.Table(table_name, metadata, autoload_with=src_engine)
    dest_table = sa.Table(table_name, metadata, autoload_with=dest_engine)
    
    # Read rows from source
    with src_engine.connect() as src_conn:
        rows = src_conn.execute(sa.select(src_table)).fetchall()
        
    if not rows:
        print(f"  * Table '{table_name}' is empty. Skipping.")
        return
        
    print(f"  * Found {len(rows)} records. Writing to target...")
    
    # Write rows to destination in chunks
    columns = src_table.columns.keys()
    records = []
    for r in rows:
        record = {col: getattr(r, col) for col in columns}
        if table_name in ["vouchers", "ledger_entries", "stock_entries"] and "tally_fields" in record:
            record["tally_fields"] = None
        records.append(record)
        
    # Insert in chunks of 500 records to prevent payload issues
    chunk_size = 500
    with dest_engine.begin() as dest_conn:
        # Check if table already has rows to avoid duplicates
        existing_count = dest_conn.execute(sa.select(sa.func.count()).select_from(dest_table)).scalar()
        if existing_count > 0:
            print(f"  * Warning: Destination table '{table_name}' already contains {existing_count} rows. Skipping to avoid duplicates.")
            return
            
        for i in range(0, len(records), chunk_size):
            chunk = records[i:i + chunk_size]
            dest_conn.execute(dest_table.insert(), chunk)
            
    print(f"  * Successfully migrated {len(records)} records for '{table_name}'.")

def main():
    print("==================================================")
    print("   CFO LENS V2 - LOCAL TO CLOUD DATA MIGRATOR   ")
    print("==================================================")
    print(f"Source: {LOCAL_DB_URL}")
    print(f"Target: {TARGET_DB_URL}")
    print("==================================================")
    
    if "supabase.co" not in TARGET_DB_URL:
        print("ERROR: Target database URL does not seem to point to Supabase.")
        print("Please check that your backend/.env file is set to the Supabase connection string.")
        sys.exit(1)
        
    confirm = input("Are you sure you want to migrate all local data to Supabase? [y/N]: ").strip().lower()
    if confirm != 'y':
        print("Migration cancelled.")
        sys.exit(0)
        
    # Create engines
    src_engine = sa.create_engine(LOCAL_DB_URL)
    dest_engine = sa.create_engine(TARGET_DB_URL)
    
    # Tables in correct dependency order (dependencies first)
    tables_order = [
        "users",
        "companies",
        "user_company_associations",
        "currencies",
        "units",
        "voucher_types",
        "stock_groups",
        "stock_items",
        "groups",
        "ledgers",
        "vouchers",
        "ledger_entries",
        "stock_entries",
        "audit_logs"
    ]
    
    try:
        # Verify connections
        with src_engine.connect() as conn:
            conn.execute(sa.text("SELECT 1"))
        print("Connected to Local PostgreSQL.")
        
        with dest_engine.connect() as conn:
            conn.execute(sa.text("SELECT 1"))
        print("Connected to Supabase Cloud Database.")
        
        # Disable trigger events or constraints temporarily if required, but
        # standard dependency-ordered inserts will pass validation constraints cleanly.
        for table in tables_order:
            migrate_table(table, src_engine, dest_engine)
            
        print("\n==================================================")
        print("MIGRATION COMPLETED SUCCESSFULLY!")
        print("==================================================")
        
    except Exception as e:
        print(f"\nMIGRATION FAILED: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
