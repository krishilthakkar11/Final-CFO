import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from app.core.config import settings

def delete_company_data():
    target_company_name = "Switchgear Industries"
    
    target_dbs = [
        ("Cloud DB", settings.DATABASE_URL),
        ("Local DB", settings.LOCAL_DATABASE_URL)
    ]

    for db_name, db_url in target_dbs:
        if not db_url:
            print(f"Skipping {db_name} (URL not set)")
            continue
            
        print(f"\n--- Deleting '{target_company_name}' data from {db_name} ---")
        try:
            engine = create_engine(db_url)
            with engine.connect() as conn:
                trans = conn.begin()
                
                # Fetch matching company_ids
                comp_rows = conn.execute(
                    text("SELECT company_id FROM companies WHERE LOWER(name) LIKE :cname"),
                    {"cname": f"%{target_company_name.lower()}%"}
                ).fetchall()
                
                if not comp_rows:
                    print(f"  No company matching '{target_company_name}' found in {db_name}.")
                    trans.commit()
                    continue
                    
                for row in comp_rows:
                    cid = str(row[0])
                    print(f"  Deleting records for company_id: {cid}")
                    
                    r0 = conn.execute(text("DELETE FROM tally_xml_logs WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r0.rowcount} xml logs")

                    r1 = conn.execute(text("DELETE FROM ledger_entries WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r1.rowcount} ledger entries")
                    
                    r2 = conn.execute(text("DELETE FROM vouchers WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r2.rowcount} vouchers")
                    
                    r3 = conn.execute(text("DELETE FROM stock_items WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r3.rowcount} stock items")

                    r3b = conn.execute(text("DELETE FROM stock_groups WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r3b.rowcount} stock groups")

                    r3c = conn.execute(text("DELETE FROM units WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r3c.rowcount} units")

                    r3d = conn.execute(text("DELETE FROM currencies WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r3d.rowcount} currencies")

                    r3e = conn.execute(text("DELETE FROM voucher_types WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r3e.rowcount} voucher types")
                    
                    r4 = conn.execute(text("DELETE FROM ledgers WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r4.rowcount} ledgers")
                    
                    r5 = conn.execute(text("DELETE FROM groups WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r5.rowcount} groups")
                    
                    r6 = conn.execute(text("DELETE FROM companies WHERE company_id = :cid"), {"cid": cid})
                    print(f"    Deleted {r6.rowcount} company record")
                
                trans.commit()
                print(f"Successfully cleaned up {db_name}.")
        except Exception as e:
            print(f"Error deleting from {db_name}: {e}")

if __name__ == "__main__":
    delete_company_data()
