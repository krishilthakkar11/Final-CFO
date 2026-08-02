import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '676ab8f4-f330-46ba-a79b-577bcdd41e12'

query = """
SELECT tally_guid, reference_number, date,
       tally_fields->>'ISCANCELLED' as is_cancelled, 
       tally_fields->>'ISOPTIONAL' as is_optional,
       tally_fields->>'ISDELETED' as is_deleted
FROM vouchers
WHERE company_id = :company_id AND voucher_type = 'Sales'
ORDER BY date;
"""

rows = db.execute(text(query), {"company_id": cid}).fetchall()
for r in rows:
    ref = r[1] or ""
    print(f"GUID: {r[0]:45s} | Ref: {ref:15s} | Date: {r[2]} | Cancelled: {r[3]} | Optional: {r[4]} | Deleted: {r[5]}")

db.close()
