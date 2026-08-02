import os
import sys
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal

def inspect():
    db = SessionLocal()
    company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447" # Aamrapali Jewellers (2025-26)

    try:
        # Check ledgers under 'Primary' or with group_name = 'Primary'
        sql = """
        SELECT l.name, l.group_name, l.opening_balance, l.is_deemed_positive
        FROM ledgers l
        WHERE l.company_id = :cid AND l.group_name = 'Primary' AND l.is_deleted = FALSE;
        """
        rows = db.execute(text(sql), {"cid": company_id}).fetchall()
        print(f"--- Ledgers with group_name = 'Primary': {len(rows)} ---")
        for name, gname, op, is_d in rows:
            print(f"  Ledger: '{name}' | Opening: {op} | IsDeemed: {is_d}")

        # Check groups whose parent_name is 'Primary' or NULL or unexpected
        sql_g = """
        SELECT name, parent_name
        FROM groups
        WHERE company_id = :cid AND is_deleted = FALSE;
        """
        g_rows = db.execute(text(sql_g), {"cid": company_id}).fetchall()
        print(f"\n--- GROUPS SUMMARY ({len(g_rows)}) ---")
        for gname, gparent in g_rows:
            print(f"  Group: '{gname:<35}' -> Parent: '{gparent}'")

    finally:
        db.close()

if __name__ == "__main__":
    inspect()
