import sys
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

# Query all ledger entries for Indirect Expenses in the target range (2025-04-01 to 2026-05-01)
query = """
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
    v.date,
    v.voucher_type,
    v.voucher_number,
    le.ledger_name,
    le.amount,
    le.is_debit
FROM ledger_entries le
JOIN cash_flow_vouchers cfv ON le.voucher_id = cfv.voucher_id
JOIN vouchers v ON le.voucher_id = v.voucher_id
JOIN ledgers l ON le.ledger_name = l.name AND le.company_id = l.company_id
WHERE le.company_id = :company_id
  AND l.group_name = 'Indirect Expenses'
ORDER BY v.date;
"""

rows = db.execute(text(query), {"company_id": cid}).fetchall()
print("Indirect Expenses entries in Cash Flow:")
total = 0.0
for r in rows:
    amount = float(r[4])
    is_debit = r[5]
    flow_type = "Outflow (Dr)" if is_debit else "Inflow (Cr)"
    print(f"Date: {r[0]} | Type: {r[1]:8s} | Num: {r[2]:4s} | Ledger: {r[3]:35s} | Amount: {amount:10.2f} | {flow_type}")
    if is_debit:
        total += amount
print(f"Total Outflow from Indirect Expenses in CFO Lens: {total:.2f}")

db.close()
