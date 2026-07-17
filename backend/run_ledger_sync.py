import os
import sys
import datetime
from sqlalchemy import text

# Add backend directory to path so app imports work (same as run_tally_sync.py)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.services.tally_client import tally_client
from app.services.tally_parser import tally_parser
from app.models.company import Company
from app.models.ledger import Ledger
from app.models.tally_log import TallyXmlLog  # Corrected from tally_xml_log to tally_log

# Toggle to batch ledger sync alphabetically.
# - Set to True to prevent Tally Prime hangs/crashes on large ledger sets (2000+).
# - Set to False to sync all ledgers in a single fast request.
ENABLE_LEDGER_BATCHING = True

def run_ledger_sync():
    print("Initiating Standalone Ledger Sync...")
    db = SessionLocal()
    try:
        # Step 1: Fetch active companies from Tally
        raw_xml = tally_client.fetch_active_companies()
        companies = tally_parser.parse_and_register_companies(db, raw_xml)
        
        for comp in companies:
            print(f"\nProcessing Ledgers for Company: {comp.name} ({comp.company_id})")
            
            # Query the latest voucher date to determine the correct financial year reference date
            latest_vch_date = db.execute(
                text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
                {"company_id": comp.company_id}
            ).scalar()
            
            if not latest_vch_date:
                latest_vch_date = datetime.date.today()
            
            if ENABLE_LEDGER_BATCHING:
                # Alphabetical groups for ledger batching
                batches = [
                    ("A-D", ["A", "B", "C", "D"]),
                    ("E-H", ["E", "F", "G", "H"]),
                    ("I-L", ["I", "J", "K", "L"]),
                    ("M-P", ["M", "N", "O", "P"]),
                    ("Q-T", ["Q", "R", "S", "T"]),
                    ("Others", "OTHERS")
                ]
                
                print(f"  Fetching Ledgers in alphabetical batches (ref date: {latest_vch_date})...")
                total_ledgers_synced = 0
                all_synced_ledger_names = []
                for label, chars in batches:
                    print(f"    Batch '{label}' ...", end=" ", flush=True)
                    ledgers_xml = tally_client.fetch_ledgers(comp.name, reference_date=latest_vch_date, filter_chars=chars)
                    
                    # Parse names from XML so we can mark deletions once at the end
                    from lxml import etree
                    try:
                        root = etree.fromstring(tally_parser.clean_xml(ledgers_xml).encode('utf-8'))
                        batch_names = [node.get("NAME") for node in root.xpath("//LEDGER") if node.get("NAME")]
                        all_synced_ledger_names.extend(batch_names)
                    except Exception:
                        pass
                        
                    # Save ledgers without triggering immediate deletion checks
                    count = tally_parser.parse_and_store_ledgers(db, comp.company_id, ledgers_xml, update_deleted=False)
                    total_ledgers_synced += count
                    print(f"{count} ledgers")
                
                # Perform the single is_deleted update at the end
                if all_synced_ledger_names:
                    db.query(Ledger).filter(
                        Ledger.company_id == comp.company_id,
                        Ledger.name.notin_(all_synced_ledger_names)
                    ).update({"is_deleted": True}, synchronize_session=False)
                    db.commit()
                print(f"  * Successfully synchronized {total_ledgers_synced} Ledgers total.")
            else:
                # Original single-query ledger sync
                print(f"  Fetching Ledgers from Tally (reference date: {latest_vch_date})...")
                ledgers_xml = tally_client.fetch_ledgers(comp.name, reference_date=latest_vch_date)
                print(f"  Parsing and saving Ledgers to database...")
                ledgers_count = tally_parser.parse_and_store_ledgers(db, comp.company_id, ledgers_xml, update_deleted=True)
                print(f"  * Successfully synchronized {ledgers_count} Ledgers.")

            # Update last sync time
            comp.last_sync_time = datetime.datetime.now(datetime.timezone.utc)
            db.commit()

        print("\n--- LEDGER SYNC COMPLETE ---")
    except Exception as e:
        print(f"\nSYNC FAILED: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    run_ledger_sync()
