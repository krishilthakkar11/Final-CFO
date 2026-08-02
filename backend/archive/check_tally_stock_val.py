import os
import sys
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal

def check_stock():
    db = SessionLocal()
    company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447" # Aamrapali Jewellers (2025-26)

    try:
        # Query stock_items closing values in DB
        sql = """
        SELECT name, tally_fields
        FROM stock_items
        WHERE company_id = :cid AND is_deleted = FALSE;
        """
        rows = db.execute(text(sql), {"cid": company_id}).fetchall()
        print(f"--- Stock Items Count in DB: {len(rows)} ---")

        total_stock_closing = 0.0
        for name, tf in rows:
            if tf and "STOCKCLOSINGVALUES.LIST" in tf:
                vals = tf["STOCKCLOSINGVALUES.LIST"]
                if isinstance(vals, dict):
                    vals = [vals]
                print(f"  Item: '{name}' | Closing Values Entries: {len(vals)}")
                for v in vals[-5:]:
                    print(f"    Date: {v.get('DATE')} | Amount: {v.get('AMOUNT')}")
                    try:
                        total_stock_closing += float(v.get('AMOUNT', 0))
                    except ValueError:
                        pass
            else:
                print(f"  Item: '{name}' | No closing values stored in JSON!")

        # Query ledgers with group_name = 'Stock-in-Hand'
        l_rows = db.execute(text("SELECT name, opening_balance, tally_fields FROM ledgers WHERE company_id = :cid AND group_name = 'Stock-in-Hand'"), {"cid": company_id}).fetchall()
        print(f"\n--- Ledgers under Stock-in-Hand: {len(l_rows)} ---")
        for lname, op, tf in l_rows:
            print(f"  Ledger: '{lname}' | OP: {op} | tally_fields: {tf}")

    finally:
        db.close()

if __name__ == "__main__":
    check_stock()
