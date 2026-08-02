import sys, datetime
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

# Calculate outflow for April 2026 only (2026-04-01 to 2026-04-30)
flow_sql = """
WITH RECURSIVE cash_bank_ledgers AS (
    SELECT name FROM ledgers 
    WHERE company_id = :company_id 
      AND group_name IN ('Bank Accounts', 'Cash-in-Hand', 'Bank OD A/c')
      AND is_deleted = FALSE
),
internal_transfers AS (
    SELECT le.voucher_id
    FROM ledger_entries le
    WHERE le.company_id = :company_id
    GROUP BY le.voucher_id
    HAVING COUNT(CASE WHEN le.ledger_name NOT IN (SELECT name FROM cash_bank_ledgers) THEN 1 END) = 0
),
cash_flow_vouchers AS (
    SELECT DISTINCT le.voucher_id
    FROM ledger_entries le
    JOIN vouchers v ON le.voucher_id = v.voucher_id
    WHERE le.company_id = :company_id
      AND le.ledger_name IN (SELECT name FROM cash_bank_ledgers)
      AND le.voucher_id NOT IN (SELECT voucher_id FROM internal_transfers)
      AND v.voucher_type != 'Contra'
      AND v.date >= '2026-04-01'
      AND v.date <= '2026-04-30'
)
SELECT 
    l.group_name,
    le.ledger_name,
    SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END) AS outflow
FROM ledger_entries le
JOIN cash_flow_vouchers cfv ON le.voucher_id = cfv.voucher_id
JOIN ledgers l ON le.ledger_name = l.name AND le.company_id = l.company_id
WHERE le.ledger_name NOT IN (SELECT name FROM cash_bank_ledgers)
GROUP BY l.group_name, le.ledger_name
HAVING SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END) > 0;
"""

rows = db.execute(text(flow_sql), {"company_id": cid}).fetchall()

print("Outflows in April 2026:")
total = 0.0
for gname, lname, outflow in rows:
    outflow = float(outflow)
    print(f"  Group: {gname} | Ledger: {lname} | Outflow: {outflow:.2f}")
    total += outflow
print(f"  TOTAL OUTFLOW IN APRIL 2026: {total:.2f}")

db.close()
