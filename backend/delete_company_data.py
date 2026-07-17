import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from sqlalchemy import text

def delete_company_data(company_name: str):
    db = SessionLocal()
    try:
        # Find the company by name
        company = db.execute(
            text("SELECT company_id, name FROM companies WHERE name = :name"),
            {"name": company_name}
        ).fetchone()

        if not company:
            print(f"Company '{company_name}' not found in the database.")
            return

        company_id = company[0]
        actual_name = company[1]
        print(f"Found Company: '{actual_name}' (ID: {company_id})")
        
        # Confirm prompt
        confirm = input(f"Are you sure you want to delete ALL data for '{actual_name}'? (yes/no): ").strip().lower()
        if confirm != "yes":
            print("Deletion cancelled.")
            return

        print("\nDeleting data...")

        # Order of deletion to respect foreign key constraints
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
            ("companies", "company_id")
        ]

        for table, col in tables:
            query = f"DELETE FROM {table} WHERE {col} = :company_id"
            result = db.execute(text(query), {"company_id": company_id})
            print(f"  - Deleted {result.rowcount} rows from {table}")

        db.commit()
        print(f"\nSuccessfully deleted all database records for '{actual_name}'.")

    except Exception as e:
        db.rollback()
        print(f"Error occurred during deletion: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    # You can change this name if needed
    delete_company_data("D'SIGN CONCEPT")
