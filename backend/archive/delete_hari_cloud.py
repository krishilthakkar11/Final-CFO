import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from sqlalchemy import create_engine, text

def delete_cloud_hari():
    print("Connecting to Cloud DB to delete 'Shree Hari Enterprise'...")
    try:
        engine = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 10})
        with engine.connect() as conn:
            companies = conn.execute(text("SELECT company_id, name FROM companies WHERE name ILIKE '%Shree Hari%' OR name ILIKE '%Hari Enterprise%'")).fetchall()
            
            if not companies:
                print("No 'Shree Hari Enterprise' company record found in Cloud DB.")
                return
                
            for comp in companies:
                cid, cname = comp
                print(f"Deleting data for company: '{cname}' (ID: {cid})...")
                
                tables = [
                    "stock_entries", "ledger_entries", "vouchers", 
                    "stock_items", "stock_groups", "units", "currencies", 
                    "voucher_types", "ledgers", "groups", "tally_xml_logs"
                ]
                
                total = 0
                for t in tables:
                    res = conn.execute(text(f"DELETE FROM {t} WHERE company_id = :cid"), {"cid": cid})
                    count = res.rowcount
                    total += count
                    if count > 0:
                        print(f"  - Deleted {count} rows from {t}")
                        
                res_c = conn.execute(text("DELETE FROM companies WHERE company_id = :cid"), {"cid": cid})
                print(f"  - Deleted company record from 'companies' ({res_c.rowcount} row)")
                
                conn.commit()
                print(f"✅ Successfully deleted total {total + res_c.rowcount} records for '{cname}' from Cloud DB!")
                
    except Exception as e:
        print(f"❌ Could not delete from Cloud DB: {e}")

if __name__ == "__main__":
    delete_cloud_hari()
