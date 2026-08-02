import sys, os
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text, inspect
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL)
conn = engine.connect()
insp = inspect(engine)

tables = insp.get_table_names()

print("=== ALL tables in Cloud DB ===")
for t in tables:
    count = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
    status = "EMPTY" if count == 0 else f"{count} rows"
    print(f"  {t}: {status}")

conn.close()
