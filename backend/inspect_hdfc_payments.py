import sys
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

query = """
SELECT v.voucher_id, v.date, v.voucher_type, v.voucher_number, le.ledger_name, le.amount, le.is_debit
FROM ledger_entries le
JOIN vouchers v ON le.voucher_id = v.voucher_id
WHERE le.company_id = :company_id
  AND le.voucher_id IN (
      SELECT voucher_id FROM ledger_entries 
      WHERE company_id = :company_id AND ledger_name = 'HDFC Car Loan A/c 134662962'
  )
  AND v.date >= '2025-04-01' AND v.date <= '2026-05-01'
ORDER BY v.date, v.voucher_id, le.is_debit DESC;
"""

rows = db.execute(text(query), {"company_id": cid}).fetchall()
print("All HDFC Car Loan vouchers and entries:")
current_vch = None
for r in rows:
    vch_id = r[0]
    if vch_id != current_vch:
        current_vch = vch_id
        print(f"\n--- Voucher {r[2]} #{r[3]} on {r[1]} ---")
    print(f"  Ledger: {r[4]:45s} | Amount: {float(r[5]):12.2f} | {'Dr' if r[6] else 'Cr'}")

db.close()
