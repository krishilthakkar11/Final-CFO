import sys
import os
import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = 'a42004ca-c75a-41bb-983f-b85fa24c95a1'
to_date = datetime.date(2026, 3, 31)

debtors_sql = """
WITH RECURSIVE cat_tree AS (
    SELECT name AS root_cat, name AS group_name
    FROM groups
    WHERE company_id = :cid AND LOWER(name) = 'sundry debtors'
    UNION ALL
    SELECT ct.root_cat, g.name AS group_name
    FROM groups g
    JOIN cat_tree ct ON LOWER(g.parent_name) = LOWER(ct.group_name)
    WHERE g.company_id = :cid
)
SELECT l.name, l.opening_balance,
       COALESCE(SUM(CASE WHEN le.is_debit = TRUE AND v.date <= :to_date THEN le.amount ELSE 0 END), 0) as dr,
       COALESCE(SUM(CASE WHEN le.is_debit = FALSE AND v.date <= :to_date THEN le.amount ELSE 0 END), 0) as cr
FROM ledgers l
JOIN cat_tree ct ON LOWER(l.group_name) = LOWER(ct.group_name)
LEFT JOIN ledger_entries le ON le.ledger_name = l.name AND le.company_id = l.company_id
LEFT JOIN vouchers v ON le.voucher_id = v.voucher_id
WHERE l.company_id = :cid
GROUP BY l.ledger_id, l.name, l.opening_balance
"""

rows = db.execute(text(debtors_sql), {'cid': cid, 'to_date': to_date}).fetchall()

tot_closing = 0.0
for r in rows:
    op_bal = float(r[1])
    dr = float(r[2])
    cr = float(r[3])
    closing = op_bal + (dr - cr)
    tot_closing += closing

print(f"\nALL DEBTOR MOVEMENTS UP TO 2026-03-31:                  {tot_closing:15.2f}")
print(f"TALLY PRIME SCREENSHOT SUNDRY DEBTORS:                  {4635234.98:15.2f}")
print(f"DIFFERENCE:                                             {4635234.98 - tot_closing:15.2f}")
