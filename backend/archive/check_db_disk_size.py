import sys, os
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
conn = engine.connect()

print("=== Postgres Size Breakdown ===")
total_size = conn.execute(text("SELECT pg_size_pretty(pg_database_size(current_database()))")).scalar()
print(f"Total DB Size on Disk: {total_size}")

tables = conn.execute(text("""
    SELECT relname AS table_name,
           pg_size_pretty(pg_total_relation_size(relid)) AS total_size
    FROM pg_catalog.pg_statio_user_tables
    ORDER BY pg_total_relation_size(relid) DESC;
""")).fetchall()

print("\nUser Tables Size:")
for t in tables:
    print(f"  {t[0]}: {t[1]}")

conn.close()
