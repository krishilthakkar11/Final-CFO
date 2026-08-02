import sys
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

query = """
SELECT v.voucher_id, v.date, v.voucher_type, v.voucher_number, le.ledger_name, le.amount, le.is_debit, l.group_name
FROM ledger_entries le
JOIN vouchers v ON le.voucher_id = v.voucher_id
JOIN ledgers l ON le.ledger_name = l.name AND le.company_id = l.company_id
WHERE le.company_id = :company_id
  AND ABS(le.amount - 60051) < 1.0
  OR ABS(le.amount - 37182.51) < 1.0
  OR ABS(le.amount - 22868.49) < 1.0;
"""

rows = db.execute(text(query), {"company_id": cid}).fetchall()
print("Matches:")
for r in rows:
    print(r)

db.close()
