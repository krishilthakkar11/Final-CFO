import sys, os
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.core.config import settings

def check_db(name_title, url):
    print(f"\n================ {name_title} ================")
    try:
        engine = create_engine(url, connect_args={"connect_timeout": 5})
        with engine.connect() as conn:
            companies = conn.execute(text("SELECT company_id, name FROM companies WHERE name ILIKE '%Shree Hari%' OR name ILIKE '%Hari Enterprise%'")).fetchall()
            
            if not companies:
                print("Company 'Shree Hari Enterprise' NOT FOUND in database.")
                return
                
            for comp in companies:
                cid, cname = comp
                print(f"Company Found: '{cname}' (ID: {cid})")
                
                v_count = conn.execute(text("SELECT COUNT(*) FROM vouchers WHERE company_id = :cid"), {"cid": cid}).scalar()
                g_count = conn.execute(text("SELECT COUNT(*) FROM groups WHERE company_id = :cid"), {"cid": cid}).scalar()
                l_count = conn.execute(text("SELECT COUNT(*) FROM ledgers WHERE company_id = :cid"), {"cid": cid}).scalar()
                items_count = conn.execute(text("SELECT COUNT(*) FROM stock_items WHERE company_id = :cid"), {"cid": cid}).scalar()
                
                print(f"   - Vouchers:    {v_count}")
                print(f"   - Groups:      {g_count}")
                print(f"   - Ledgers:     {l_count}")
                print(f"   - Stock Items: {items_count}")
    except Exception as e:
        print(f"Error connecting to {name_title}: {e}")

if __name__ == "__main__":
    check_db("Cloud Database (Render)", settings.DATABASE_URL)
    check_db("Local Database", settings.LOCAL_DATABASE_URL)
