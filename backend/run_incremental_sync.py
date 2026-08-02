import os
import sys
import datetime
import calendar
from sqlalchemy import text

# Add parent directory to path so app imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.services.tally_client import tally_client
from app.services.tally_parser import tally_parser
import app.models

# Database Sync Target Toggles
SYNC_TO_CLOUD = True   # Set to False if you don't want to update Cloud DB
SYNC_TO_LOCAL = True   # Set to False if you don't want to update Local Postgres

BATCH_SIZE_MONTHS = 1

def get_target_sessions():
    from app.core.config import settings
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    sessions = []
    if SYNC_TO_CLOUD:
        sessions.append(("Cloud DB", SessionLocal()))
    
    if SYNC_TO_LOCAL and hasattr(settings, "LOCAL_DATABASE_URL") and settings.LOCAL_DATABASE_URL:
        try:
            local_engine = create_engine(settings.LOCAL_DATABASE_URL, pool_pre_ping=True)
            LocalSession = sessionmaker(autocommit=False, autoflush=False, bind=local_engine)
            sessions.append(("Local DB", LocalSession()))
        except Exception as e:
            print(f"[Warning] Could not connect to Local DB for sync: {e}")
            
    return sessions

from concurrent.futures import ThreadPoolExecutor, as_completed

def execute_on_all_dbs(db_sessions, store_fn, *args):
    if not db_sessions:
        return 0

    if len(db_sessions) == 1:
        label, db = db_sessions[0]
        try:
            cnt = store_fn(db, *args)
            return cnt if cnt else 0
        except Exception as e:
            print(f"    (Warning on {label}: {e})")
            return 0

    result_count = 0
    def _worker(label, db):
        try:
            cnt = store_fn(db, *args)
            return label, cnt if cnt else 0, None
        except Exception as e:
            return label, 0, e

    with ThreadPoolExecutor(max_workers=len(db_sessions)) as executor:
        futures = [executor.submit(_worker, label, db) for label, db in db_sessions]
        for future in as_completed(futures):
            label, cnt, err = future.result()
            if err:
                print(f"    (Warning on {label}: {err})")
            elif cnt:
                result_count = max(result_count, cnt)

    return result_count

def run_incremental_sync():
    db_sessions = get_target_sessions()
    if not db_sessions:
        print("No active database sync targets enabled.")
        return

    active_labels = [label for label, _ in db_sessions]
    print(f"Initiating Incremental Tally Sync across target databases: {active_labels}...")
    primary_db = db_sessions[0][1]

    try:
        # Step 1: Query Tally for active companies list
        raw_xml = tally_client.fetch_active_companies()
        print("Tally Response received successfully. Registering companies...")
        
        # Step 2: Parse XML and register companies in all active databases
        companies = []
        for label, db in db_sessions:
            comps = tally_parser.parse_and_register_companies(db, raw_xml)
            if not companies:
                companies = comps
        
        print("\n--- BEGINNING INCREMENTAL SYNC ---")
        for comp in companies:
            print(f"\nProcessing Company: {comp.name} ({comp.company_id})")

            # Safety Check: Verify that Tally is executing requests against the correct company
            actual_company = tally_client.get_current_executing_company(comp.name)
            if actual_company and actual_company.lower() != comp.name.lower():
                print(f"  ERROR: Tally is executing queries against '{actual_company}', but we requested '{comp.name}'.")
                print(f"  Please ensure '{comp.name}' is the active company highlighted in Tally Prime's window.")
                print(f"  Skipping '{comp.name}' sync to prevent data mismatch.")
                continue

            # Step 3: Sync Master Data (Fast)
            print(f"  Updating Master Data (Groups, Stock Items, Voucher Types)...")
            groups_xml = tally_client.fetch_groups(comp.name)
            execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_groups, comp.company_id, groups_xml)

            sg_xml = tally_client.fetch_stock_groups(comp.name)
            execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_stock_groups, comp.company_id, sg_xml)

            unit_xml = tally_client.fetch_units(comp.name)
            execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_units, comp.company_id, unit_xml)

            curr_xml = tally_client.fetch_currencies(comp.name)
            execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_currencies, comp.company_id, curr_xml)

            si_xml = tally_client.fetch_stock_items(comp.name)
            execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_stock_items, comp.company_id, si_xml)

            vt_xml = tally_client.fetch_voucher_types(comp.name)
            execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_voucher_types, comp.company_id, vt_xml)

            today = datetime.date.today()

            # Step 4: Check MAX ALTERID or MAX Date for Incremental Sync
            existing_max_alter_id = primary_db.execute(
                text("SELECT MAX(CAST(tally_fields->>'ALTERID' AS BIGINT)) FROM vouchers WHERE company_id = :company_id"),
                {"company_id": comp.company_id}
            ).scalar() or 0

            delta_sync_success = False
            if existing_max_alter_id > 0:
                print(f"  Performing fast ALTERID Delta Sync (min ALTERID: {existing_max_alter_id})...")
                try:
                    delta_v_xml = tally_client.fetch_vouchers_by_alter_id(comp.name, existing_max_alter_id)
                    delta_count = execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_vouchers, comp.company_id, delta_v_xml)
                    print(f"  * Fast Delta Sync complete: {delta_count} vouchers updated/inserted.")
                    try:
                        si_val_xml = tally_client.fetch_stock_items(comp.name, reference_date=today)
                        execute_on_all_dbs(db_sessions, tally_parser.parse_and_append_stock_item_closing_values, comp.company_id, si_val_xml, today)
                        print(f"  * Synced Closing Stock Valuation as of {today}.")
                    except Exception as ex:
                        print(f"  (Warning: Stock valuation sync error: {ex})")

                    delta_sync_success = True
                    
                    try:
                        del_xml = tally_client.fetch_deleted_vouchers(comp.name, existing_max_alter_id)
                        if del_xml and "<MASTERDELETE>" in del_xml:
                            from lxml import etree
                            cleaned_del = tally_parser.clean_xml(del_xml)
                            del_root = etree.fromstring(cleaned_del.encode('utf-8'))
                            del_guids = [n.text.strip() for n in del_root.xpath("//GUID") if n.text]
                            if del_guids:
                                for _, target_db in db_sessions:
                                    target_db.execute(
                                        text("UPDATE vouchers SET is_deleted = true WHERE company_id = :cid AND tally_guid IN :guids"),
                                        {"cid": comp.company_id, "guids": tuple(del_guids)}
                                    )
                                    target_db.commit()
                                print(f"  * Synced {len(del_guids)} deleted vouchers.")
                    except Exception:
                        pass
                except Exception as ex:
                    print(f"  (Warning: Delta sync fallback to date-based incremental: {ex})")

            # Fallback to Date-based Incremental Sync if ALTERID is not present yet
            if not delta_sync_success:
                existing_max_date = primary_db.execute(
                    text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
                    {"company_id": comp.company_id}
                ).scalar()

                today = datetime.date.today()

                if existing_max_date:
                    # Start 7 days before latest existing date to catch any backdated edits
                    sync_start = max(datetime.date(2022, 4, 1), existing_max_date - datetime.timedelta(days=7))
                    # Move to 1st of that month
                    sync_start = datetime.date(sync_start.year, sync_start.month, 1)
                else:
                    sync_start = datetime.date(2022, 4, 1)

                print(f"  Syncing Vouchers incrementally for period ({sync_start} -> {today})...")
                batch_from = sync_start
                total_vouchers = 0

                while batch_from <= today:
                    end_month = batch_from.month + BATCH_SIZE_MONTHS - 1
                    end_year = batch_from.year
                    while end_month > 12:
                        end_month -= 12
                        end_year += 1
                    last_day = calendar.monthrange(end_year, end_month)[1]
                    batch_to = min(datetime.date(end_year, end_month, last_day), today)

                    period_label = batch_from.strftime("%b %Y")
                    print(f"    {period_label} ({batch_from} -> {batch_to}) ...", end=" ", flush=True)
                    v_xml = tally_client.fetch_vouchers_for_period(comp.name, batch_from, batch_to)
                    count = execute_on_all_dbs(db_sessions, tally_parser.parse_and_store_vouchers, comp.company_id, v_xml)
                    total_vouchers += count
                    print(f"{count} vouchers" if count > 0 else "(empty)")

                    # Move to next month
                    if batch_to.month == 12:
                        batch_from = datetime.date(batch_to.year + 1, 1, 1)
                    else:
                        batch_from = datetime.date(batch_to.year, batch_to.month + 1, 1)

                try:
                    si_val_xml = tally_client.fetch_stock_items(comp.name, reference_date=today)
                    execute_on_all_dbs(db_sessions, tally_parser.parse_and_append_stock_item_closing_values, comp.company_id, si_val_xml, today)
                    print(f"  * Synced Closing Stock Valuation as of {today}.")
                except Exception as ex:
                    print(f"  (Warning: Stock valuation sync error: {ex})")

                print(f"  * Incremental Voucher Sync Complete! Total: {total_vouchers} vouchers.")

        print("\n==========================================")
        print(" INCREMENTAL TALLY SYNC SUCCESSFUL")
        print("==========================================")

    finally:
        for label, db in db_sessions:
            try:
                db.close()
            except Exception:
                pass

if __name__ == "__main__":
    run_incremental_sync()
