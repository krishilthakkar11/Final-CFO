import sys, datetime
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

# Calculate cash flow breakdown for the period 2025-04-01 to 2026-05-01
sql = """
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
      AND v.date >= '2025-04-01'
      AND v.date <= '2026-05-01'
)
SELECT 
    l.group_name,
    SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END) AS inflow,
    SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END) AS outflow
FROM ledger_entries le
JOIN cash_flow_vouchers cfv ON le.voucher_id = cfv.voucher_id
JOIN ledgers l ON le.ledger_name = l.name AND le.company_id = l.company_id
WHERE le.ledger_name NOT IN (SELECT name FROM cash_bank_ledgers)
GROUP BY l.group_name
ORDER BY l.group_name;
"""

rows = db.execute(text(sql), {"company_id": cid}).fetchall()

print("CFO Lens Group Cash Flow Breakdown (2025-04-01 to 2026-05-01):")
for r in rows:
    print(f"Group: {r[0]:30s} | Inflow: {float(r[1]):12.2f} | Outflow: {float(r[2]):12.2f}")

db.close()
