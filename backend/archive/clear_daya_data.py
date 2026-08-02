"""
Script to wipe all financial data (vouchers, ledger entries, ledgers, groups) 
specifically for Daya Construction from both Cloud DB and Local DB.
"""
import sys
import os
from sqlalchemy import create_engine, text

sys.path.insert(0, os.path.dirname(__file__))
from app.core.config import settings

COMPANY_NAME_KEYWORD = "Daya Construction"

def wipe_company_data(db_url, db_label):
    print(f"\n==================================================")
    print(f" Wiping '{COMPANY_NAME_KEYWORD}' data on {db_label}")
    print(f"==================================================")

    engine = create_engine(db_url, pool_pre_ping=True)
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            # 1. Find Company ID
            r = conn.execute(
                text("SELECT company_id, name FROM companies WHERE name ILIKE :name"),
                {"name": f"%{COMPANY_NAME_KEYWORD}%"}
            ).fetchall()

            if not r:
                print(f"[!] No company matching '{COMPANY_NAME_KEYWORD}' found in {db_label}.")
                trans.rollback()
                return

            for cid, name in r:
                cid_str = str(cid)
                print(f"Targeting Company: '{name}' (ID: {cid_str})")

                # Delete dependent records in cascading order
                res_se = conn.execute(text("DELETE FROM stock_entries WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_se} stock_entries")

                res_le = conn.execute(text("DELETE FROM ledger_entries WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_le} ledger_entries")

                res_v = conn.execute(text("DELETE FROM vouchers WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_v} vouchers")

                res_si = conn.execute(text("DELETE FROM stock_items WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_si} stock_items")

                res_sg = conn.execute(text("DELETE FROM stock_groups WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_sg} stock_groups")

                res_u = conn.execute(text("DELETE FROM units WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_u} units")

                res_c = conn.execute(text("DELETE FROM currencies WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_c} currencies")

                res_vt = conn.execute(text("DELETE FROM voucher_types WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_vt} voucher_types")

                res_l = conn.execute(text("DELETE FROM ledgers WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_l} ledgers")

                res_g = conn.execute(text("DELETE FROM groups WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                print(f"  - Deleted {res_g} groups")

                # Try clearing tally_xml_logs if table exists
                try:
                    res_xml = conn.execute(text("DELETE FROM tally_xml_logs WHERE company_id = :cid"), {"cid": cid_str}).rowcount
                    print(f"  - Deleted {res_xml} tally_xml_logs")
                except Exception:
                    pass

            trans.commit()
            print(f"Successfully purged all company data for {COMPANY_NAME_KEYWORD} on {db_label}.\n")
        except Exception as e:
            trans.rollback()
            print(f"[ERROR] Failed to wipe data on {db_label}: {e}")

if __name__ == "__main__":
    if settings.DATABASE_URL:
        wipe_company_data(settings.DATABASE_URL, "Cloud DB (Render/Supabase)")

    if hasattr(settings, "LOCAL_DATABASE_URL") and settings.LOCAL_DATABASE_URL:
        try:
            wipe_company_data(settings.LOCAL_DATABASE_URL, "Local Postgres DB")
        except Exception as e:
            print(f"[Notice] Local DB wipe: {e}")
