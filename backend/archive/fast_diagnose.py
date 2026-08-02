import os
import sys
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.models.tally_log import TallyXmlLog
from app.models.company import Company
from app.models.ledger import Ledger
from app.models.group import Group

def fast_diagnose():
    db = SessionLocal()
    company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447" # Aamrapali Jewellers (2025-26)

    try:
        # Single query to calculate balance for ALL ledgers in the company
        sql = """
        WITH ledger_sums AS (
            SELECT le.ledger_name, SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END) AS m_val
            FROM ledger_entries le
            JOIN vouchers v ON le.voucher_id = v.voucher_id
            WHERE le.company_id = :cid AND v.date <= '2026-07-02'
            GROUP BY le.ledger_name
        )
        SELECT l.name, l.group_name, l.opening_balance, l.is_deemed_positive, COALESCE(ls.m_val, 0) AS m_val
        FROM ledgers l
        LEFT JOIN ledger_sums ls ON l.name = ls.ledger_name
        WHERE l.company_id = :cid AND l.is_deleted = FALSE;
        """
        rows = db.execute(text(sql), {"cid": company_id}).fetchall()
        print(f"Total Ledgers in DB: {len(rows)}")

        group_totals = {}
        for name, group_name, op_bal, is_deemed, m_val in rows:
            op_f = float(op_bal) if op_bal else 0.0
            signed_op = op_f if is_deemed else -op_f
            net_val = signed_op + float(m_val)

            group_totals[group_name] = group_totals.get(group_name, 0.0) + net_val

        print("\n--- ALL GROUP TOTALS (Sorted by absolute amount) ---")
        for gname, total in sorted(group_totals.items(), key=lambda x: abs(x[1]), reverse=True):
            if abs(total) > 100:
                print(f"  Group: '{gname:<35}' | Net Total: Rs. {total:>15,.2f}")

        # Check sub-groups under Current Assets in groups table
        sql_tree = """
        WITH RECURSIVE cat_tree AS (
            SELECT name AS root_cat, name AS group_name, parent_name
            FROM groups
            WHERE company_id = :cid AND LOWER(name) IN ('current assets', 'current liabilities', 'fixed assets', 'loans (liability)', 'capital account')
            UNION ALL
            SELECT ct.root_cat, g.name AS group_name, g.parent_name
            FROM groups g
            JOIN cat_tree ct ON LOWER(g.parent_name) = LOWER(ct.group_name)
            WHERE g.company_id = :cid
        )
        SELECT root_cat, group_name, parent_name FROM cat_tree;
        """
        tree_rows = db.execute(text(sql_tree), {"cid": company_id}).fetchall()
        
        ca_groups = {r[1] for r in tree_rows if r[0].lower() == 'current assets'}
        cl_groups = {r[1] for r in tree_rows if r[0].lower() == 'current liabilities'}

        ca_sum = sum(group_totals.get(g, 0.0) for g in ca_groups)
        cl_sum = sum(group_totals.get(g, 0.0) for g in cl_groups)

        print(f"\n==========================================")
        print(f" RECURSIVE GROUP TREE CALCULATION:")
        print(f"   Current Assets Total      : Rs. {ca_sum:>15,.2f}")
        print(f"   Current Liabilities Total : Rs. {cl_sum:>15,.2f}")
        print(f"==========================================")

        print("\n--- Sub-groups under Current Assets & their balances: ---")
        for g in sorted(ca_groups):
            val = group_totals.get(g, 0.0)
            print(f"  Sub-group: '{g:<35}' -> Rs. {val:>15,.2f}")

    finally:
        db.close()

if __name__ == "__main__":
    fast_diagnose()
