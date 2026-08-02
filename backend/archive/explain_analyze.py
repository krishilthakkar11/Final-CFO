"""
Run EXPLAIN ANALYZE on the actual custom-date query patterns from analytics_service.py
against the LOCAL database which has real data (175K vouchers, 470K ledger entries).
"""
import sys, os, datetime
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.core.config import settings

engine = create_engine(settings.LOCAL_DATABASE_URL)
conn = engine.connect()

# Pick a company with significant data
company_row = conn.execute(text("""
    SELECT c.company_id, c.name, COUNT(v.voucher_id) as vcount
    FROM companies c
    JOIN vouchers v ON c.company_id = v.company_id
    GROUP BY c.company_id, c.name
    ORDER BY vcount DESC
    LIMIT 1
""")).fetchone()

company_id = str(company_row[0])
company_name = company_row[1]
voucher_count = company_row[2]
print(f"Testing with: {company_name} ({voucher_count} vouchers)\n")

# Get some real ledger names for this company
ledger_rows = conn.execute(text("""
    SELECT DISTINCT le.ledger_name 
    FROM ledger_entries le 
    WHERE le.company_id = :cid 
    LIMIT 10
"""), {"cid": company_id}).fetchall()
ledger_names = [r[0] for r in ledger_rows]
print(f"Sample ledgers: {ledger_names[:3]}...\n")

# ============================================================
# QUERY 1: The main custom-date query (P&L movements within FY)
# This is the exact query from analytics_service.py line 300-309
# ============================================================
print("=" * 80)
print("QUERY 1: P&L movements within date range (THE main custom-date query)")
print("=" * 80)

explain1 = conn.execute(text("""
EXPLAIN ANALYZE
SELECT le.ledger_name,
       COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END), 0)
FROM ledger_entries le
JOIN vouchers v ON le.voucher_id = v.voucher_id
WHERE le.company_id = :company_id
  AND le.ledger_name = ANY(:ledger_names)
  AND v.date >= :fy_start AND v.date <= :to_date
GROUP BY le.ledger_name
"""), {
    "company_id": company_id,
    "ledger_names": ledger_names,
    "fy_start": datetime.date(2025, 4, 1),
    "to_date": datetime.date(2026, 7, 31),
}).fetchall()

for row in explain1:
    print(row[0])

# ============================================================
# QUERY 2: Balance Sheet movements <= to_date
# From analytics_service.py line 254-263
# ============================================================
print("\n" + "=" * 80)
print("QUERY 2: Balance Sheet movements <= to_date")
print("=" * 80)

explain2 = conn.execute(text("""
EXPLAIN ANALYZE
SELECT le.ledger_name,
       COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END), 0)
FROM ledger_entries le
JOIN vouchers v ON le.voucher_id = v.voucher_id
WHERE le.company_id = :company_id
  AND le.ledger_name = ANY(:ledger_names)
  AND v.date <= :to_date
GROUP BY le.ledger_name
"""), {
    "company_id": company_id,
    "ledger_names": ledger_names,
    "to_date": datetime.date(2026, 7, 31),
}).fetchall()

for row in explain2:
    print(row[0])

# ============================================================
# QUERY 3: MAX(alter_id) for incremental sync
# ============================================================
print("\n" + "=" * 80)
print("QUERY 3: MAX(alter_id) for incremental sync")
print("=" * 80)

explain3 = conn.execute(text("""
EXPLAIN ANALYZE
SELECT MAX(CAST(tally_fields->>'ALTERID' AS INTEGER))
FROM vouchers
WHERE company_id = :company_id
"""), {"company_id": company_id}).fetchall()

for row in explain3:
    print(row[0])

conn.close()
print("\n\nDone!")
