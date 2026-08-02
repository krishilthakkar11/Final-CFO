import sys
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

# Let's find if there are any vouchers of type 'Payment' that affect the loan ledger and also have other debit entries
sql = """
SELECT v.date, v.voucher_type, v.voucher_number, le.ledger_name, le.amount, le.is_debit
FROM ledger_entries le
JOIN vouchers v ON le.voucher_id = v.voucher_id
WHERE le.company_id = :cid 
  AND v.voucher_type = 'Payment'
  AND le.voucher_id IN (
      SELECT DISTINCT voucher_id 
      FROM ledger_entries 
      WHERE company_id = :cid AND ledger_name = 'Aditya Birla Finance Ltd.A/c.No.ABBARTL_00000071047'
  )
ORDER BY v.date, le.ledger_name;
"""

rows = db.execute(text(sql), {"cid": cid}).fetchall()

print("Payment vouchers affecting Aditya Birla:")
current_vnum = None
for r in rows:
    if r[2] != current_vnum:
        print(f"\nPayment Voucher #{r[2]} | Date: {r[0]}")
        current_vnum = r[2]
    print(f"  Ledger: {r[3]} | Amount: {r[4]} | Debit: {r[5]}")

db.close()
