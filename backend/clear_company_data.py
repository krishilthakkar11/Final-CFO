import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.core.config import settings
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Database Sync Target Toggles
SYNC_TO_CLOUD = True  # Clear Supabase Cloud PostgreSQL
SYNC_TO_LOCAL = True  # Clear Local PostgreSQL (localhost:5432)

def get_target_sessions():
    sessions = []
    if SYNC_TO_CLOUD:
        sessions.append(("Cloud DB (Supabase)", SessionLocal()))
    
    if SYNC_TO_LOCAL and hasattr(settings, "LOCAL_DATABASE_URL") and settings.LOCAL_DATABASE_URL:
        try:
            local_engine = create_engine(settings.LOCAL_DATABASE_URL, pool_pre_ping=True)
            LocalSession = sessionmaker(autocommit=False, autoflush=False, bind=local_engine)
            sessions.append(("Local DB (PostgreSQL)", LocalSession()))
        except Exception as e:
            print(f"[Warning] Could not connect to Local DB: {e}")
            
    return sessions

def clear_company_data(company_name: str, skip_confirm: bool = False):
    sessions = get_target_sessions()
    if not sessions:
        print("No active database sessions enabled.")
        return

    print("=" * 60)
    print(f"  TARGET COMPANY SEARCH: '{company_name}'")
    print(f"  ENABLED DATABASES:     {[name for name, _ in sessions]}")
    print("=" * 60)

    if not skip_confirm:
        confirm = input(f"Are you sure you want to delete ALL data entries for '{company_name}' across {[name for name, _ in sessions]}? (yes/no): ").strip().lower()
        if confirm != "yes":
            print("Deletion cancelled.")
            return

    tables = [
        ("stock_entries", "company_id"),
        ("ledger_entries", "company_id"),
        ("vouchers", "company_id"),
        ("stock_items", "company_id"),
        ("stock_groups", "company_id"),
        ("units", "company_id"),
        ("currencies", "company_id"),
        ("voucher_types", "company_id"),
        ("ledgers", "company_id"),
        ("groups", "company_id"),
        ("tally_xml_logs", "company_id")
    ]

    for label, db in sessions:
        try:
            print(f"\n--- Clearing data on {label} ---")
            company = db.execute(
                text("SELECT company_id, name FROM companies WHERE name ILIKE :name"),
                {"name": f"%{company_name}%"}
            ).fetchone()

            if not company:
                print(f"  * Company '{company_name}' not found in {label}. Skipping.")
                continue

            company_id = company[0]
            actual_name = company[1]
            total_deleted = 0

            for table, col in tables:
                query = f"DELETE FROM {table} WHERE {col} = :company_id"
                result = db.execute(text(query), {"company_id": company_id})
                count = result.rowcount
                total_deleted += count
                if count > 0:
                    print(f"  - Cleared {count:>6} rows from '{table}'")

            db.commit()
            print(f"SUCCESS ({label}): Cleared {total_deleted:,} records for '{actual_name}'.")
        except Exception as e:
            db.rollback()
            print(f"ERROR on {label}: {e}")
        finally:
            db.close()

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "Daya Construction"
    clear_company_data(target, skip_confirm=True)

