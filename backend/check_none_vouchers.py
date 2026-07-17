import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '676ab8f4-f330-46ba-a79b-577bcdd41e12'

# Find all vouchers with None voucher_number
query = """
SELECT tally_guid, voucher_type, date, reference_number, party_ledger_name
FROM vouchers
WHERE company_id = :company_id AND voucher_number IS NULL
ORDER BY date;
"""

rows = db.execute(text(query), {"company_id": cid}).fetchall()
print("Vouchers with Null voucher_number:")
for r in rows:
    print(r)

db.close()
