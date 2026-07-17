import sys
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

# Find any ledger entries or vouchers with amounts or differences like 60051, 37182.51, 22868.49
query = """
SELECT v.voucher_id, v.date, v.voucher_type, v.voucher_number, le.ledger_name, le.amount, le.is_debit
FROM ledger_entries le
JOIN vouchers v ON le.voucher_id = v.voucher_id
WHERE le.company_id = :company_id
  AND le.amount IN (60051.00, 37182.51, 22868.49)
ORDER BY v.date;
"""

rows = db.execute(text(query), {"company_id": cid}).fetchall()
print("Exact amount matches in ledger entries:")
for r in rows:
    print(r)

print("\nLet's check for any vouchers that contain HDFC Car Loan or Aditya Birla:")
query2 = """
SELECT v.voucher_id, v.date, v.voucher_type, v.voucher_number, le.ledger_name, le.amount, le.is_debit
FROM ledger_entries le
JOIN vouchers v ON le.voucher_id = v.voucher_id
WHERE le.company_id = :company_id
  AND (LOWER(le.ledger_name) LIKE '%hdfc car%' OR LOWER(le.ledger_name) LIKE '%aditya birla%')
  AND v.date >= '2025-04-01' AND v.date <= '2026-05-01'
ORDER BY v.date;
"""
rows2 = db.execute(text(query2), {"company_id": cid}).fetchall()
for r in rows2:
    print(r)

db.close()
