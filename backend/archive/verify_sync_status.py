import os
import sys
from sqlalchemy import text, create_engine
from sqlalchemy.orm import sessionmaker

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.core.config import settings

def verify():
    dbs = []
    dbs.append(("Cloud DB", SessionLocal()))

    if hasattr(settings, "LOCAL_DATABASE_URL") and settings.LOCAL_DATABASE_URL:
        try:
            local_engine = create_engine(settings.LOCAL_DATABASE_URL)
            LocalSession = sessionmaker(bind=local_engine)
            dbs.append(("Local DB", LocalSession()))
        except Exception as e:
            print(f"Could not connect to Local DB: {e}")

    company_id = "89c803b1-9ec2-408d-9f4e-2c89ab7ed447"

    for label, db in dbs:
        print(f"--- Checking {label} ---")
        try:
            # Query min/max date
            res_dates = db.execute(
                text("SELECT MIN(date), MAX(date), COUNT(*) FROM vouchers WHERE company_id = :cid"),
                {"cid": company_id}
            ).fetchone()
            print(f"  Vouchers Min Date: {res_dates[0]}, Max Date: {res_dates[1]}, Total Count: {res_dates[2]}")

            # Query count for June and July 2026
            june_count = db.execute(
                text("SELECT COUNT(*) FROM vouchers WHERE company_id = :cid AND date >= '2026-06-01' AND date <= '2026-06-30'"),
                {"cid": company_id}
            ).scalar()

            july_count = db.execute(
                text("SELECT COUNT(*) FROM vouchers WHERE company_id = :cid AND date >= '2026-07-01' AND date <= '2026-07-31'"),
                {"cid": company_id}
            ).scalar()

            # Query Max ALTERID
            max_alter_id = db.execute(
                text("SELECT MAX(CAST(tally_fields->>'ALTERID' AS BIGINT)) FROM vouchers WHERE company_id = :cid"),
                {"cid": company_id}
            ).scalar()

            print(f"  June 2026 Vouchers: {june_count}")
            print(f"  July 2026 Vouchers: {july_count}")
            print(f"  Max ALTERID stored: {max_alter_id}")
        except Exception as ex:
            print(f"  Error querying {label}: {ex}")
        finally:
            db.close()

if __name__ == "__main__":
    verify()
