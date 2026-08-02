import os
import sys
import datetime

# Add parent directory to path so app imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.models.company import Company
from app.models.tally_log import TallyXmlLog

def init_data():
    print("Initializing developer seed data...")
    db = SessionLocal()
    try:
        # Check if Multicore Engineering already exists
        existing = db.query(Company).filter(Company.name == "Multicore Engineering").first()
        if existing:
            print(f"Company '{existing.name}' already exists in database with ID: {existing.company_id}")
            return
        
        # Create new Company record
        new_company = Company(
            name="Multicore Engineering",
            start_date=datetime.datetime(2019, 4, 1),
            has_gst=True,
            has_stock=True,
            has_cost_centre=True,
            has_bill_wise=True
        )
        db.add(new_company)
        db.commit()
        db.refresh(new_company)
        
        print(f"SUCCESS: Created company '{new_company.name}' with ID: {new_company.company_id}")
        
    except Exception as e:
        db.rollback()
        print(f"ERROR: Failed to initialize seed data. Details: {e}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    init_data()
