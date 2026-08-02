import sys, os
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
conn = engine.connect()

indexes = conn.execute(text("""
    SELECT
        tablename,
        indexname,
        indexdef
    FROM
        pg_indexes
    WHERE
        schemaname = 'public'
    ORDER BY
        tablename,
        indexname;
""")).fetchall()

print("=== Current Database Indexes ===")
for idx in indexes:
    print(f"Table: {idx[0]} | Index: {idx[1]}")
    print(f"  Def: {idx[2]}\n")

conn.close()
