import os
import sys
import datetime
from sqlalchemy import text

# Add parent directory and backend directory to path so app imports work
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(AGENT_DIR)
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")

if getattr(sys, 'frozen', False):
    bundle_dir = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    if bundle_dir not in sys.path:
        sys.path.insert(0, bundle_dir)

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.core.db import SessionLocal
from app.services.tally_client import tally_client
from app.services.tally_parser import tally_parser
import app.models
from app.models.tally_log import TallyXmlLog
from app.models.company import Company
from app.models.user import User
from app.models.audit_log import AuditLog
from app.models.group import Group
from app.models.ledger import Ledger
from app.models.stock_group import StockGroup
from app.models.stock_item import StockItem
from app.models.unit import Unit
from app.models.currency import Currency
from app.models.voucher_type import VoucherType
from app.models.voucher import Voucher
from app.models.ledger_entry import LedgerEntry
from app.models.stock_entry import StockEntry


# How far back to go when syncing a brand new company for the first time.

# Change this if you have companies with data older than 2010.
BATCH_SYNC_START_YEAR = 2022


# Batch size in months for fetching vouchers.
# Options: 1 (monthly), 3 (quarterly), 6 (half-yearly), 12 (yearly).
# Smaller batches prevent Tally from crashing on large companies.
BATCH_SIZE_MONTHS = 1


# Toggle to batch ledger sync alphabetically. Set to True to prevent Tally Prime crashes on large ledger sets (2000+).
# Set to False to sync all ledgers in a single request.
ENABLE_LEDGER_BATCHING = True

# Database Sync Target Toggles
SYNC_TO_CLOUD = True   # Set to False if you don't want to update Cloud DB (Render)
SYNC_TO_LOCAL = True   # Set to False if you don't want to update Local Postgres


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

def execute_on_all_dbs_per_company(db_sessions, store_fn, db_company_map, comp_name, *args):
    if not db_sessions:
        return 0

    def _get_cid(label, default_id=None):
        return db_company_map.get(label, {}).get(comp_name, default_id)

    if len(db_sessions) == 1:
        label, db = db_sessions[0]
        cid = _get_cid(label)
        try:
            cnt = store_fn(db, cid, *args)
            return cnt if cnt else 0
        except Exception as e:
            print(f"    (Warning on {label}: {e})")
            return 0

    result_count = 0
    def _worker(label, db):
        cid = _get_cid(label)
        try:
            cnt = store_fn(db, cid, *args)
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

def run_sync():
    db_sessions = get_target_sessions()
    if not db_sessions:
        print("No active database sync targets enabled.")
        return

    active_labels = [label for label, _ in db_sessions]
    print(f"Initiating Tally Sync across target databases: {active_labels}...")
    primary_db = db_sessions[0][1]

    try:
        # Step 1: Query Tally for active companies list
        raw_xml = tally_client.fetch_active_companies()
        print("Tally Response received successfully. Registering companies...")
        
        # Step 2: Parse XML and register companies in all active databases
        company_id_map = {}
        db_company_map = {}

        # Pre-populate company_id_map from any database that already has companies registered
        for label, db in db_sessions:
            try:
                for existing_comp in db.query(Company).all():
                    if existing_comp.name and existing_comp.name not in company_id_map:
                        company_id_map[existing_comp.name] = str(existing_comp.company_id)
            except Exception:
                pass

        companies = []
        for label, db in db_sessions:
            comps = tally_parser.parse_and_register_companies(db, raw_xml, company_id_map=company_id_map)
            db_company_map[label] = {c.name: c.company_id for c in comps}
            if not companies:
                companies = comps
            for c in comps:
                if c.name not in company_id_map:
                    company_id_map[c.name] = str(c.company_id)
        
        print("\n--- BEGINNING MASTER DATA SYNC ---")
        for comp in companies:
            print(f"\nProcessing Company: {comp.name} ({comp.company_id})")

            # Safety Check: Verify that Tally is executing requests against the correct company
            actual_company = tally_client.get_current_executing_company(comp.name)
            if actual_company and actual_company.lower() != comp.name.lower():
                print(f"  ERROR: Tally is executing queries against '{actual_company}', but we requested '{comp.name}'.")
                print(f"  Please ensure '{comp.name}' is the active company highlighted in Tally Prime's window.")
                print(f"  Skipping '{comp.name}' sync to prevent data mismatch.")
                continue

            # Step 3: Sync Groups
            print(f"  Fetching Account Groups from Tally...")
            groups_xml = tally_client.fetch_groups(comp.name)
            for label, db in db_sessions:
                try:
                    c_id = db_company_map.get(label, {}).get(comp.name, comp.company_id)
                    g_log = TallyXmlLog(company_id=c_id, payload_type="groups_metadata", raw_xml=groups_xml, status="pending")
                    db.add(g_log)
                    db.commit()
                except Exception:
                    pass
            print(f"  Parsing and saving Groups to database...")
            groups_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_groups, db_company_map, comp.name, groups_xml)
            print(f"  * Successfully synchronized {groups_count} Groups.")

            # Step 4: Sync Stock Groups
            print(f"  Fetching Stock Groups from Tally...")
            sg_xml = tally_client.fetch_stock_groups(comp.name)
            for label, db in db_sessions:
                try:
                    c_id = db_company_map.get(label, {}).get(comp.name, comp.company_id)
                    sg_log = TallyXmlLog(company_id=c_id, payload_type="stock_groups_metadata", raw_xml=sg_xml, status="pending")
                    db.add(sg_log)
                    db.commit()
                except Exception:
                    pass
            print(f"  Parsing and saving Stock Groups...")
            sg_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_stock_groups, db_company_map, comp.name, sg_xml)
            print(f"  * Successfully synchronized {sg_count} Stock Groups.")

            # Step 5: Sync Units
            print(f"  Fetching Units of Measure from Tally...")
            unit_xml = tally_client.fetch_units(comp.name)
            for label, db in db_sessions:
                try:
                    c_id = db_company_map.get(label, {}).get(comp.name, comp.company_id)
                    u_log = TallyXmlLog(company_id=c_id, payload_type="units_metadata", raw_xml=unit_xml, status="pending")
                    db.add(u_log)
                    db.commit()
                except Exception:
                    pass
            print(f"  Parsing and saving Units...")
            unit_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_units, db_company_map, comp.name, unit_xml)
            print(f"  * Successfully synchronized {unit_count} Units.")

            # Step 6: Sync Currencies
            print(f"  Fetching Currencies from Tally...")
            curr_xml = tally_client.fetch_currencies(comp.name)
            for label, db in db_sessions:
                try:
                    c_id = db_company_map.get(label, {}).get(comp.name, comp.company_id)
                    c_log = TallyXmlLog(company_id=c_id, payload_type="currencies_metadata", raw_xml=curr_xml, status="pending")
                    db.add(c_log)
                    db.commit()
                except Exception:
                    pass
            print(f"  Parsing and saving Currencies...")
            curr_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_currencies, db_company_map, comp.name, curr_xml)
            print(f"  * Successfully synchronized {curr_count} Currencies.")

            # Step 7: Sync Stock Items
            print(f"  Fetching Stock Items from Tally...")
            si_xml = tally_client.fetch_stock_items(comp.name)
            for label, db in db_sessions:
                try:
                    c_id = db_company_map.get(label, {}).get(comp.name, comp.company_id)
                    si_log = TallyXmlLog(company_id=c_id, payload_type="stock_items_metadata", raw_xml=si_xml, status="pending")
                    db.add(si_log)
                    db.commit()
                except Exception:
                    pass
            print(f"  Parsing and saving Stock Items...")
            si_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_stock_items, db_company_map, comp.name, si_xml)
            print(f"  * Successfully synchronized {si_count} Stock Items.")

            # Step 8: Sync Voucher Types
            print(f"  Fetching Voucher Types from Tally...")
            vt_xml = tally_client.fetch_voucher_types(comp.name)
            for label, db in db_sessions:
                try:
                    c_id = db_company_map.get(label, {}).get(comp.name, comp.company_id)
                    vt_log = TallyXmlLog(company_id=c_id, payload_type="voucher_types_metadata", raw_xml=vt_xml, status="pending")
                    db.add(vt_log)
                    db.commit()
                except Exception:
                    pass
            print(f"  Parsing and saving Voucher Types...")
            vt_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_voucher_types, db_company_map, comp.name, vt_xml)
            print(f"  * Successfully synchronized {vt_count} Voucher Types.")

            # Step 9: Sync Vouchers via monthly batch (replaces SHOWALL)
            # Fetches one month at a time using SVFROMDATE/SVTODATE.
            # Tally respects these date overrides regardless of the active UI period,
            # so no manual period selection in Tally is ever needed.
            # Each monthly batch stays well under ~1000 vouchers, preventing Tally crashes.
            #
            # Smart start date:
            #   - Company already has vouchers → start from its earliest FY (covers re-syncs)
            #   - Brand new company            → start from BATCH_SYNC_START_YEAR
            primary_label = db_sessions[0][0]
            primary_cid = db_company_map.get(primary_label, {}).get(comp.name, comp.company_id)

            existing_min_date = primary_db.execute(
                text("SELECT MIN(date) FROM vouchers WHERE company_id = :company_id"),
                {"company_id": primary_cid}
            ).scalar()

            existing_max_alter_id = primary_db.execute(
                text("SELECT MAX(CAST(tally_fields->>'ALTERID' AS BIGINT)) FROM vouchers WHERE company_id = :company_id"),
                {"company_id": primary_cid}
            ).scalar() or 0

            delta_sync_success = False
            if existing_max_alter_id > 0:
                print(f"  Performing fast ALTERID Delta Sync (min ALTERID: {existing_max_alter_id})...")
                try:
                    delta_v_xml = tally_client.fetch_vouchers_by_alter_id(comp.name, existing_max_alter_id)
                    delta_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_vouchers, db_company_map, comp.name, delta_v_xml)
                    print(f"  * Fast Delta Sync complete: {delta_count} vouchers updated/inserted.")
                    delta_sync_success = True
                    
                    try:
                        del_xml = tally_client.fetch_deleted_vouchers(comp.name, existing_max_alter_id)
                        if del_xml and "<MASTERDELETE>" in del_xml:
                            from lxml import etree
                            cleaned_del = tally_parser.clean_xml(del_xml)
                            del_root = etree.fromstring(cleaned_del.encode('utf-8'))
                            del_guids = [n.text.strip() for n in del_root.xpath("//GUID") if n.text]
                            if del_guids:
                                for target_lbl, target_db in db_sessions:
                                    target_cid = db_company_map.get(target_lbl, {}).get(comp.name, comp.company_id)
                                    target_db.execute(
                                        text("UPDATE vouchers SET is_deleted = true WHERE company_id = :cid AND tally_guid IN :guids"),
                                        {"cid": target_cid, "guids": tuple(del_guids)}
                                    )
                                    target_db.commit()
                                print(f"  * Synced {len(del_guids)} deleted vouchers.")
                    except Exception:
                        pass
                except Exception as ex:
                    print(f"  (Warning: Delta sync fallback to batched sync: {ex})")

            # Ensure virtual ledgers exist for the company across all target databases
            from app.models.ledger import Ledger
            for target_lbl, target_db in db_sessions:
                target_cid = db_company_map.get(target_lbl, {}).get(comp.name, comp.company_id)
                sales_bills_to_make = target_db.query(Ledger).filter(
                    Ledger.company_id == target_cid,
                    Ledger.name == "Sales Bills to Make"
                ).first()
                if not sales_bills_to_make:
                    sales_bills_to_make = Ledger(
                        company_id=target_cid,
                        name="Sales Bills to Make",
                        group_name="Sales Accounts",
                        is_deleted=False,
                        tally_fields={"LEDGERCLOSINGVALUES.LIST": []}
                    )
                    target_db.add(sales_bills_to_make)

                purchase_bills_to_come = target_db.query(Ledger).filter(
                    Ledger.company_id == target_cid,
                    Ledger.name == "Purchase Bills to Come"
                ).first()
                if not purchase_bills_to_come:
                    purchase_bills_to_come = Ledger(
                        company_id=target_cid,
                        name="Purchase Bills to Come",
                        group_name="Purchase Accounts",
                        is_deleted=False,
                        tally_fields={"LEDGERCLOSINGVALUES.LIST": []}
                    )
                    target_db.add(purchase_bills_to_come)
                target_db.commit()

            total_vouchers = 0
            if not delta_sync_success:
                if existing_min_date:
                    ref_year = existing_min_date.year if existing_min_date.month >= 4 else existing_min_date.year - 1
                    sync_start = datetime.date(ref_year, 4, 1)
                else:
                    sync_start = datetime.date(BATCH_SYNC_START_YEAR, 4, 1)

                today = datetime.date.today()
                print(f"  Syncing Vouchers via batched blocks ({sync_start} -> {today})...")
                batch_from = sync_start
                import calendar

                day_before = sync_start - datetime.timedelta(days=1)
                try:
                    print(f"  Fetching opening stock values as of {day_before}...")
                    si_val_xml = tally_client.fetch_stock_items(comp.name, reference_date=day_before)
                    execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_append_stock_item_closing_values, db_company_map, comp.name, si_val_xml, day_before)
                except Exception as ex:
                    print(f"      (Warning: Failed to fetch opening stock values as of {day_before}: {ex})")

                while batch_from <= today:
                    # Calculate end of period based on configured batch size
                    end_month = batch_from.month + BATCH_SIZE_MONTHS - 1
                    end_year = batch_from.year
                    while end_month > 12:
                        end_month -= 12
                        end_year += 1
                    last_day = calendar.monthrange(end_year, end_month)[1]
                    batch_to = datetime.date(end_year, end_month, last_day)
                    batch_to = min(batch_to, today)

                    # Format period label
                    if BATCH_SIZE_MONTHS == 1:
                        period_label = batch_from.strftime("%b %Y")
                    else:
                        period_label = f"{batch_from.strftime('%b %Y')} to {batch_to.strftime('%b %Y')}"

                    print(f"    {period_label} ({batch_from} -> {batch_to}) ...", end=" ", flush=True)
                    v_xml = tally_client.fetch_vouchers_for_period(comp.name, batch_from, batch_to)
                    count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_vouchers, db_company_map, comp.name, v_xml)
                    total_vouchers += count
                    print(f"{count} vouchers" if count > 0 else "(empty)")

                    # Fetch and store stock item values at EACH month-end within this batch period (Smart Way)
                    sub_from = batch_from
                    while sub_from <= batch_to:
                        sub_last_day = calendar.monthrange(sub_from.year, sub_from.month)[1]
                        sub_to = datetime.date(sub_from.year, sub_from.month, sub_last_day)
                        sub_to = min(sub_to, today)
                        
                        try:
                            si_val_xml = tally_client.fetch_stock_items(comp.name, reference_date=sub_to)
                            execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_append_stock_item_closing_values, db_company_map, comp.name, si_val_xml, sub_to)
                        except Exception as ex:
                            print(f"\n      (Warning: Failed to fetch stock item values as of {sub_to}: {ex})")
                        
                        # Fetch Trial Balance for the month-end date and calculate provisional balances
                        try:
                            tb_xml = tally_client.fetch_trial_balance(comp.name, sync_start, sub_to)
                            
                            tb_sales_total = tally_parser.parse_trial_balance_group_balance(tb_xml, "Sales Accounts")
                            tb_purchase_total = tally_parser.parse_trial_balance_group_balance(tb_xml, "Purchase Accounts")
                            
                            sales_invoiced_sum = primary_db.execute(
                                text("""
                                    SELECT COALESCE(SUM(CASE WHEN le.is_debit = false THEN le.amount ELSE -le.amount END), 0.0)
                                    FROM ledger_entries le
                                    JOIN vouchers v ON le.voucher_id = v.voucher_id
                                    JOIN ledgers l ON le.ledger_name = l.name AND l.company_id = :company_id
                                    WHERE l.company_id = :company_id
                                      AND le.company_id = :company_id
                                      AND l.group_name = 'Sales Accounts'
                                      AND l.name NOT IN ('Sales Bills to Make')
                                      AND v.date >= :sync_start
                                      AND v.date <= :target_date
                                """),
                                {"company_id": primary_cid, "sync_start": sync_start, "target_date": sub_to}
                            ).scalar()
                            
                            purchase_invoiced_sum = primary_db.execute(
                                text("""
                                    SELECT COALESCE(SUM(CASE WHEN le.is_debit = true THEN le.amount ELSE -le.amount END), 0.0)
                                    FROM ledger_entries le
                                    JOIN vouchers v ON le.voucher_id = v.voucher_id
                                    JOIN ledgers l ON le.ledger_name = l.name AND l.company_id = :company_id
                                    WHERE l.company_id = :company_id
                                      AND le.company_id = :company_id
                                      AND l.group_name = 'Purchase Accounts'
                                      AND l.name NOT IN ('Purchase Bills to Come')
                                      AND v.date >= :sync_start
                                      AND v.date <= :target_date
                                """),
                                {"company_id": primary_cid, "sync_start": sync_start, "target_date": sub_to}
                            ).scalar()
                            
                            date_str = sub_to.strftime("%Y%m%d")
                            
                            for target_lbl, target_db in db_sessions:
                                target_cid = db_company_map.get(target_lbl, {}).get(comp.name, comp.company_id)
                                # Update Sales Bills to Make closing values
                                sales_ledger = target_db.query(Ledger).filter(Ledger.company_id == target_cid, Ledger.name == "Sales Bills to Make").first()
                                if sales_ledger:
                                    tf = sales_ledger.tally_fields or {}
                                    hist = tf.get("LEDGERCLOSINGVALUES.LIST", [])
                                    if not isinstance(hist, list):
                                        hist = [hist] if hist else []
                                    hist = [entry for entry in hist if entry.get("DATE") != date_str]
                                    diff_sales = tb_sales_total - float(sales_invoiced_sum)
                                    hist.append({"DATE": date_str, "AMOUNT": f"{diff_sales:.2f}"})
                                    hist.sort(key=lambda x: x.get("DATE", ""))
                                    tf["LEDGERCLOSINGVALUES.LIST"] = hist
                                    sales_ledger.tally_fields = tf
                                    from sqlalchemy.orm.attributes import flag_modified
                                    flag_modified(sales_ledger, "tally_fields")
                                    target_db.add(sales_ledger)

                                # Update Purchase Bills to Come closing values
                                purchase_ledger = target_db.query(Ledger).filter(Ledger.company_id == target_cid, Ledger.name == "Purchase Bills to Come").first()
                                if purchase_ledger:
                                    tf = purchase_ledger.tally_fields or {}
                                    hist = tf.get("LEDGERCLOSINGVALUES.LIST", [])
                                    if not isinstance(hist, list):
                                        hist = [hist] if hist else []
                                    hist = [entry for entry in hist if entry.get("DATE") != date_str]
                                    diff_purchase = tb_purchase_total - float(purchase_invoiced_sum)
                                    hist.append({"DATE": date_str, "AMOUNT": f"{diff_purchase:.2f}"})
                                    hist.sort(key=lambda x: x.get("DATE", ""))
                                    tf["LEDGERCLOSINGVALUES.LIST"] = hist
                                    purchase_ledger.tally_fields = tf
                                    from sqlalchemy.orm.attributes import flag_modified
                                    flag_modified(purchase_ledger, "tally_fields")
                                    target_db.add(purchase_ledger)
                                    
                                target_db.commit()
                        except Exception as ex:
                            print(f"\n      (Warning: Failed to fetch provisional balances as of {sub_to}: {ex})")
                        
                        # Advance to next month
                        if sub_from.month == 12:
                            sub_from = datetime.date(sub_from.year + 1, 1, 1)
                        else:
                            sub_from = datetime.date(sub_from.year, sub_from.month + 1, 1)

                    # Advance batch_from to the start of the next period
                    next_month = batch_from.month + BATCH_SIZE_MONTHS
                    next_year = batch_from.year
                    while next_month > 12:
                        next_month -= 12
                        next_year += 1
                    batch_from = datetime.date(next_year, next_month, 1)


            # Log the completed batch sync
            for target_lbl, target_db in db_sessions:
                target_cid = db_company_map.get(target_lbl, {}).get(comp.name, comp.company_id)
                try:
                    v_log = TallyXmlLog(
                        company_id=target_cid,
                        payload_type="vouchers_batch",
                        raw_xml=f"Batch sync: {sync_start} to {today}, total={total_vouchers}",
                        status="parsed"
                    )
                    target_db.add(v_log)
                    target_db.commit()
                except Exception:
                    pass
            print(f"  * Successfully synchronized {total_vouchers} Vouchers total.")

            # Step 10: Sync Ledgers AFTER vouchers
            # Query the latest voucher date to determine the correct SVFROMDATE.
            latest_vch_date = primary_db.execute(
                text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
                {"company_id": primary_cid}
            ).scalar()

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
                
                print(f"  Fetching Ledgers in alphabetical batches...")
                total_ledgers_synced = 0
                all_tally_master_names = []
                try:
                    from lxml import etree
                    from app.services.tally_parser import clean_xml
                    master_xml = tally_client.fetch_ledgers(comp.name)
                    master_root = etree.fromstring(clean_xml(master_xml).encode('utf-8'))
                    for node in master_root.xpath("//LEDGER"):
                        name_node = node.find("NAME")
                        name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                        if name:
                            name = name.strip()
                        if name:
                            all_tally_master_names.append(name)
                except Exception as ex:
                    print(f"  Notice: Master name extraction error: {ex}")




                # Save ledgers via alphabetical batches
                for label, chars in batches:
                    print(f"    Batch '{label}' ...", end=" ", flush=True)
                    ledgers_xml = tally_client.fetch_ledgers(comp.name, filter_chars=chars)
                    count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_ledgers, db_company_map, comp.name, ledgers_xml, False)
                    total_ledgers_synced += count
                    print(f"{count} ledgers")
                
                # Perform soft-deletion update across all target DBs using complete master name list
                if all_tally_master_names:
                    for target_lbl, target_db in db_sessions:
                        target_cid = db_company_map.get(target_lbl, {}).get(comp.name, comp.company_id)
                        try:
                            target_db.query(Ledger).filter(
                                Ledger.company_id == target_cid,
                                Ledger.name.notin_(all_tally_master_names)
                            ).update({"is_deleted": True}, synchronize_session=False)
                            target_db.commit()
                        except Exception as ex:
                            print(f"  Notice: Ledger deletion update error: {ex}")

                print(f"  * Successfully synchronized {total_ledgers_synced} Ledgers total.")
            else:
                # Original single-query ledger sync
                print(f"  Fetching Ledgers from Tally (reference date: {latest_vch_date})...")
                ledgers_xml = tally_client.fetch_ledgers(comp.name, reference_date=latest_vch_date)
                print(f"  Parsing and saving Ledgers to database...")
                ledgers_count = execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_store_ledgers, db_company_map, comp.name, ledgers_xml, True)
                print(f"  * Successfully synchronized {ledgers_count} Ledgers.")

            # If the company uses manual stock ledgers (not integrated), fetch opening balance of stock ledgers
            # as of sync_start, and store them as a closing value on day_before.
            if not comp.is_integrated:
                try:
                    print(f"  Syncing opening stock ledger balances as of {sync_start}...")
                    day_before = sync_start - datetime.timedelta(days=1)
                    ledgers_xml_start = tally_client.fetch_ledgers(comp.name, reference_date=sync_start)
                    execute_on_all_dbs_per_company(db_sessions, tally_parser.parse_and_append_ledger_opening_as_closing, db_company_map, comp.name, ledgers_xml_start, day_before)
                except Exception as ex:
                    print(f"      (Warning: Failed to fetch opening stock ledger values: {ex})")

            # Update last sync time across all databases
            for target_lbl, db in db_sessions:
                target_cid = db_company_map.get(target_lbl, {}).get(comp.name, comp.company_id)
                try:
                    c = db.query(Company).filter(Company.company_id == target_cid).first()
                    if c:
                        c.last_sync_time = datetime.datetime.now(datetime.timezone.utc)
                    db.commit()
                except Exception:
                    pass

            # Rebuild monthly ledger summaries across target databases
            from app.services.summary_builder import summary_builder
            for label, db in db_sessions:
                try:
                    sum_count = summary_builder.rebuild_monthly_summaries(db, str(comp.company_id))
                    print(f"  * Monthly ledger summaries rebuilt on {label} ({sum_count} summary rows).")
                except Exception as ex:
                    print(f"  (Warning: Failed to rebuild monthly summaries on {label}: {ex})")

            # Post-commit cache invalidation & background pre-warm
            from app.core.cache import cfo_cache
            from app.services.analytics_precompute import trigger_background_precompute
            purged = cfo_cache.invalidate_company(str(comp.company_id))
            print(f"  * Cache invalidated for {comp.name}: Purged {purged} entries.")

            # Purge live Render Cloud RAM cache automatically if reachable
            try:
                import urllib.request
                from config import REMOTE_CLEAR_CACHE_URL
                remote_url = f"{REMOTE_CLEAR_CACHE_URL}?company_id={comp.company_id}"
                req = urllib.request.Request(remote_url, method="POST")
                with urllib.request.urlopen(req, timeout=5):
                    print(f"  * Remote Render Cloud cache cleared for {comp.name}.")
            except Exception:
                pass

            # Also purge Localhost backend cache if running locally
            try:
                import urllib.request
                local_url = f"http://localhost:8000/api/v1/analytics/clear-cache?company_id={comp.company_id}"
                req = urllib.request.Request(local_url, method="POST")
                with urllib.request.urlopen(req, timeout=10):
                    print(f"  * Localhost backend cache cleared for {comp.name}.")
            except Exception as ex:
                print(f"  Notice: Could not clear localhost cache: {ex}")


            trigger_background_precompute(str(comp.company_id))
            print(f"  * Background pre-computation triggered for {comp.name}.")

        
        print("\n--- SYNC METRICS COMPLETED ---")
        for comp in companies:
            primary_db.refresh(comp)
            g_count = primary_db.query(Group).filter(Group.company_id == comp.company_id).count()
            l_count = primary_db.query(Ledger).filter(Ledger.company_id == comp.company_id).count()
            sg_count = primary_db.query(StockGroup).filter(StockGroup.company_id == comp.company_id).count()
            si_count = primary_db.query(StockItem).filter(StockItem.company_id == comp.company_id).count()
            u_count = primary_db.query(Unit).filter(Unit.company_id == comp.company_id).count()
            c_count = primary_db.query(Currency).filter(Currency.company_id == comp.company_id).count()
            vt_count = primary_db.query(VoucherType).filter(VoucherType.company_id == comp.company_id).count()
            v_count = primary_db.query(Voucher).filter(Voucher.company_id == comp.company_id).count()
            le_count = primary_db.query(LedgerEntry).filter(LedgerEntry.company_id == comp.company_id).count()
            se_count = primary_db.query(StockEntry).filter(StockEntry.company_id == comp.company_id).count()
            
            print(f"Company: {comp.name}")
            print(f"  +-- ID: {comp.company_id}")
            print(f"  +-- GST Enabled: {comp.has_gst}")
            print(f"  +-- Inventory Enabled: {comp.has_stock}")
            print(f"  +-- Groups Synced: {g_count}")
            print(f"  +-- Ledgers Synced: {l_count}")
            print(f"  +-- Stock Groups Synced: {sg_count}")
            print(f"  +-- Stock Items Synced: {si_count}")
            print(f"  +-- Units Synced: {u_count}")
            print(f"  +-- Currencies Synced: {c_count}")
            print(f"  +-- Voucher Types Synced: {vt_count}")
            print(f"  +-- Vouchers Synced: {v_count}")
            print(f"  +-- Ledger Entries Synced: {le_count}")
            print(f"  +-- Stock Entries Synced: {se_count}")
            print(f"  +-- Last Synced At: {comp.last_sync_time}")
        
        # Check logs count
        logs_count = primary_db.query(TallyXmlLog).count()
        print(f"\nTotal Tally XML logs stored in DB: {logs_count}")
        print("-------------------------------")
        
    except Exception as e:
        print(f"\nSYNC FAILED: {e}")
        sys.exit(1)
    finally:
        for _, db in db_sessions:
            try:
                db.close()
            except Exception:
                pass

if __name__ == "__main__":
    run_sync()
