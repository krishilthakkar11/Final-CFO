import os
import sys
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.models.tally_log import TallyXmlLog
from app.models.company import Company
from app.models.ledger import Ledger
from app.models.group import Group

def diagnose():
    db = SessionLocal()
    company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447" # Aamrapali Jewellers (2025-26)

    try:
        # 1. Inspect groups recursively under "Current Assets"
        sql_ca_groups = """
        WITH RECURSIVE cat_tree AS (
            SELECT name AS root_cat, name AS group_name
            FROM groups
            WHERE company_id = :company_id AND LOWER(name) IN ('current assets', 'current liabilities')
            UNION ALL
            SELECT ct.root_cat, g.name AS group_name
            FROM groups g
            JOIN cat_tree ct ON LOWER(g.parent_name) = LOWER(ct.group_name)
            WHERE g.company_id = :company_id
        )
        SELECT ct.root_cat, l.name, l.group_name, l.opening_balance, l.is_deemed_positive
        FROM ledgers l
        JOIN cat_tree ct ON LOWER(l.group_name) = LOWER(ct.group_name)
        WHERE l.company_id = :company_id AND l.is_deleted = FALSE;
        """
        rows = db.execute(text(sql_ca_groups), {"company_id": company_id}).fetchall()
        print(f"--- Ledgers found under Current Assets & Current Liabilities: {len(rows)} ---")

        ca_ledgers = [r for r in rows if r[0].lower() == 'current assets']
        cl_ledgers = [r for r in rows if r[0].lower() == 'current liabilities']

        print(f"Current Assets Ledgers Count: {len(ca_ledgers)}")
        print(f"Current Liabilities Ledgers Count: {len(cl_ledgers)}")

        total_ca_closing = 0.0
        for root_cat, name, group_name, op_bal, is_deemed in ca_ledgers:
            op_val = float(op_bal) if op_bal is not None else 0.0
            signed_op = op_val if is_deemed else -op_val
            
            sql_m = """
            SELECT SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
            FROM ledger_entries le
            JOIN vouchers v ON le.voucher_id = v.voucher_id
            WHERE le.company_id = :company_id 
              AND le.ledger_name = :l_name
              AND v.date <= '2026-07-02'
              AND NOT (v.voucher_type IN ('Attendance', 'Memorandum', 'Optional', 'Reversing Journal', 'Sales Order', 'Purchase Order'));
            """
            m_val = float(db.execute(text(sql_m), {"company_id": company_id, "l_name": name}).scalar() or 0.0)
            closing = signed_op + m_val
            total_ca_closing += closing
            if abs(closing) > 50000:
                print(f"  [{group_name}] {name:<35} | OP: {signed_op:>12,.2f} | Movements: {m_val:>12,.2f} | Closing: {closing:>12,.2f}")

        print(f"\nTOTAL CALCULATED CURRENT ASSETS CLOSING: Rs. {total_ca_closing:,.2f}")

        # Let's inspect ALL groups in database and their parent groups
        all_groups = db.execute(text("SELECT name, parent_name FROM groups WHERE company_id = :cid AND is_deleted = FALSE"), {"cid": company_id}).fetchall()
        print(f"\n--- ALL GROUPS ({len(all_groups)}) ---")
        for gname, gparent in all_groups:
            if any(k in gname.lower() or (gparent and k in gparent.lower()) for k in ['asset', 'liabil', 'debtor', 'creditor', 'bank', 'cash', 'stock']):
                print(f"  Group: '{gname}' -> Parent: '{gparent}'")

        # Let's check ALL ledgers in database with large balances
        all_ledgers = db.execute(text("SELECT name, group_name, opening_balance, is_deemed_positive FROM ledgers WHERE company_id = :cid AND is_deleted = FALSE"), {"cid": company_id}).fetchall()
        print(f"\n--- LARGE LEDGERS ACROSS ALL GROUPS (Absolute Balance > 1,00,000) ---")
        for lname, gname, op, is_d in all_ledgers:
            sql_m = "SELECT SUM(CASE WHEN is_debit = TRUE THEN amount ELSE -amount END) FROM ledger_entries WHERE company_id = :cid AND ledger_name = :lname AND date <= '2026-07-02'"
            m = float(db.execute(text(sql_m), {"cid": company_id, "lname": lname}).scalar() or 0.0)
            op_f = float(op) if op else 0.0
            signed_op = op_f if is_d else -op_f
            clos = signed_op + m
            if abs(clos) > 100000:
                print(f"  Ledger: '{lname:<35}' | Group: '{gname:<25}' | Opening: {signed_op:>12,.2f} | Movements: {m:>12,.2f} | Total: {clos:>12,.2f}")

    finally:
        db.close()

if __name__ == "__main__":
    diagnose()
