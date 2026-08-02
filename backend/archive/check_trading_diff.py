import sys
sys.path.append('backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()

comp = db.execute(text(
    "SELECT company_id, name FROM companies WHERE name ILIKE :name"
), {"name": "%yogeshwar%"}).fetchone()
print(f"Company: {comp.name} ({comp.company_id})")
cid = comp.company_id

# ── 1. Net transaction totals for Direct Expense / Direct Income / Stock groups ──
print("\n\n=== Group-level NET transaction totals (Direct/Stock) ===")
group_totals = db.execute(text("""
    SELECT l.group_name,
           SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END) AS net_amount,
           COUNT(le.ledger_entry_id) AS entry_count
    FROM ledger_entries le
    JOIN ledgers l
      ON l.name = le.ledger_name
     AND l.company_id = le.company_id
    WHERE le.company_id = :cid
      AND (
          l.group_name ILIKE '%direct%'
          OR l.group_name = 'Stock-in-Hand'
      )
    GROUP BY l.group_name
    ORDER BY l.group_name
"""), {"cid": cid}).fetchall()

print(f"{'Group':<30} {'Net Amount':>18} {'Entries':>10}")
print("-" * 60)
for r in group_totals:
    print(f"{r.group_name:<30} {float(r.net_amount):>18.2f} {r.entry_count:>10}")

# ── 2. Individual ledgers in Direct groups with their net amounts ──
print("\n\n=== Individual Direct Expense / Income ledger totals ===")
ledger_totals = db.execute(text("""
    SELECT l.name, l.group_name,
           l.opening_balance,
           SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END) AS net_txn,
           l.opening_balance + SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END) AS closing_balance
    FROM ledger_entries le
    JOIN ledgers l
      ON l.name = le.ledger_name
     AND l.company_id = le.company_id
    WHERE le.company_id = :cid
      AND l.group_name ILIKE '%direct%'
    GROUP BY l.name, l.group_name, l.opening_balance
    HAVING ABS(SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END)) > 0
    ORDER BY l.group_name, ABS(l.opening_balance + SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END)) DESC
"""), {"cid": cid}).fetchall()

print(f"{'Ledger Name':<45} {'Group':<22} {'Opening Bal':>14} {'Net Txn':>14} {'Closing Bal':>14}")
print("-" * 112)
for r in ledger_totals:
    print(f"{r.name:<45} {r.group_name:<22} {float(r.opening_balance):>14.2f} {float(r.net_txn):>14.2f} {float(r.closing_balance):>14.2f}")

# ── 3. Search for 32,310 anywhere ──
print("\n\n=== Ledgers whose net transactions are near 32,310 (any group) ===")
near = db.execute(text("""
    SELECT l.name, l.group_name,
           SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END) AS net_txn
    FROM ledger_entries le
    JOIN ledgers l
      ON l.name = le.ledger_name
     AND l.company_id = le.company_id
    WHERE le.company_id = :cid
    GROUP BY l.name, l.group_name
    HAVING ABS(ABS(SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END)) - 32310) < 500
    ORDER BY ABS(ABS(SUM(CASE WHEN le.is_debit THEN le.amount ELSE -le.amount END)) - 32310)
"""), {"cid": cid}).fetchall()

if near:
    print(f"{'Ledger Name':<45} {'Group':<25} {'Net Txn':>14}")
    print("-" * 87)
    for r in near:
        print(f"{r.name:<45} {r.group_name:<25} {float(r.net_txn):>14.2f}")
else:
    print("  None found near 32,310")

db.close()
