import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from app.core.config import settings
from app.core.db import SessionLocal
from app.services.summary_builder import summary_builder

def backfill_all():
    print("=== BACKFILLING MONTHLY LEDGER SUMMARIES ===")
    
    # 1. Run on Local DB
    if settings.LOCAL_DATABASE_URL:
        print("\n--- Processing Local DB ---")
        try:
            local_engine = create_engine(settings.LOCAL_DATABASE_URL)
            with local_engine.connect() as conn:
                companies = conn.execute(text("SELECT company_id, name FROM companies")).fetchall()
                print(f"Found {len(companies)} companies in Local DB.")
                
                from sqlalchemy.orm import sessionmaker
                LocalSession = sessionmaker(bind=local_engine)
                db = LocalSession()
                
                for cid, name in companies:
                    count = summary_builder.rebuild_monthly_summaries(db, str(cid))
                    print(f"  [OK] {name}: Built {count} summary records.")
                db.close()
        except Exception as e:
            print(f"  [FAIL] Local DB backfill error: {e}")

    # 2. Run on Cloud DB (if any companies exist)
    if settings.DATABASE_URL:
        print("\n--- Processing Cloud DB ---")
        try:
            cloud_engine = create_engine(settings.DATABASE_URL)
            with cloud_engine.connect() as conn:
                companies = conn.execute(text("SELECT company_id, name FROM companies")).fetchall()
                print(f"Found {len(companies)} companies in Cloud DB.")
                
                from sqlalchemy.orm import sessionmaker
                CloudSession = sessionmaker(bind=cloud_engine)
                db = CloudSession()
                
                for cid, name in companies:
                    count = summary_builder.rebuild_monthly_summaries(db, str(cid))
                    print(f"  [OK] {name}: Built {count} summary records.")
                db.close()
        except Exception as e:
            print(f"  [FAIL] Cloud DB backfill error: {e}")

    print("\n[DONE] Backfill complete!")

if __name__ == "__main__":
    backfill_all()
