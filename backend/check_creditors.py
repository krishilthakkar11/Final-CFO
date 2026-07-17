import sys
sys.path.insert(0, 'backend')
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()

# 1. Look for groups
groups = db.execute(text("SELECT name, parent_name FROM groups WHERE name ILIKE '%Sundry Creditors%' OR name ILIKE '%EXP%'")).fetchall()
print("=== Groups in Database ===")
for g in groups:
    print(f"Group: {g[0]} | Parent: {g[1]}")

# 2. Look for ledgers belonging to any group matching "Sundry Creditors for Exp" or similar
ledgers = db.execute(text("SELECT name, group_name FROM ledgers WHERE name ILIKE '%EXP%' OR group_name ILIKE '%EXP%'")).fetchall()
print("\n=== Ledgers / Groups referencing EXP ===")
for l in ledgers:
    print(f"Ledger: {l[0]} | Group: {l[1]}")

db.close()
