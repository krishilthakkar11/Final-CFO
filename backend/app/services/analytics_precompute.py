import time
import datetime
import threading
from typing import List
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.db import SessionLocal
from app.core.cache import cfo_cache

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
from app.models.monthly_ledger_summary import MonthlyLedgerSummary

def get_current_year_dates(db: Session, company_id: str) -> tuple[datetime.date, datetime.date]:
    """
    Dynamically returns (fromDate, toDate) for the Current Year:
    - fromDate: April 1st of the current FY (based on latest voucher date or today)
    - toDate: Last day of the last complete month
    """
    latest_vch_date = db.execute(
        text("SELECT MAX(date) FROM vouchers WHERE company_id = :cid"),
        {"cid": company_id}
    ).scalar()
    
    ref_date = latest_vch_date if latest_vch_date else datetime.date.today()
    month = ref_date.month
    year = ref_date.year
    day = ref_date.day
    fy_start_year = year if month >= 4 else year - 1
    
    from_date = datetime.date(fy_start_year, 4, 1)

    # Check if ref_date is the last day of its month
    if month == 12:
        next_month_start = datetime.date(year + 1, 1, 1)
    else:
        next_month_start = datetime.date(year, month + 1, 1)
    last_day_of_ref_month = next_month_start - datetime.timedelta(days=1)

    if day >= last_day_of_ref_month.day:
        # Ref month is complete!
        to_date = last_day_of_ref_month
    else:
        # Ref month is in progress (e.g. Jul 13), select last day of prev month
        first_of_ref_month = datetime.date(year, month, 1)
        to_date = first_of_ref_month - datetime.timedelta(days=1)

    if to_date < from_date:
        to_date = datetime.date(fy_start_year, 4, 30)

    return from_date, to_date

def precompute_company_workspace(company_id: str):
    """
    Pre-computes and caches the core workspace warmup (/workspace-warmup) and modal drilldowns (/prewarm)
    for both the dynamic Current Year and standard FY periods. Thread-safe.
    """
    db = SessionLocal()
    try:
        from app.api.routers.analytics import get_workspace_warmup
        from app.api.routers.drill_down import prewarm_modal_drilldowns

        user = db.query(User).first()
        if not user:
            return

        # Precompute target periods: Dynamic Current Year + FY 25-26 + FY 24-25
        cur_from, cur_to = get_current_year_dates(db, company_id)
        target_periods = [
            (cur_from, cur_to),
            (datetime.date(2025, 4, 1), datetime.date(2026, 3, 31)),
            (datetime.date(2024, 4, 1), datetime.date(2025, 3, 31)),
        ]

        t0 = time.time()
        for from_date, to_date in target_periods:
            print(f"[Pre-Compute Worker] Pre-computing workspace for company {company_id} ({from_date} to {to_date})...")
            # 1. Warmup core dashboard cards
            get_workspace_warmup(company_id, from_date, to_date, db, user)

            # 2. Prewarm all modal drilldowns
            prewarm_modal_drilldowns(company_id, from_date, to_date, db, user)

        t1 = time.time()
        print(f"[Pre-Compute Worker] SUCCESS: Pre-computed company {company_id} in {(t1 - t0) * 1000:.2f}ms.")
    except Exception as e:
        print(f"[Pre-Compute Worker] Error pre-computing workspace for {company_id}: {e}")
    finally:
        db.close()


def trigger_background_precompute(company_id: str):
    """
    Launches a daemon thread to pre-compute workspace for company_id without blocking callers.
    """
    thread = threading.Thread(
        target=precompute_company_workspace,
        args=(company_id,),
        daemon=True
    )
    thread.start()

def precompute_all_existing_companies():
    """
    Pre-computes workspace caches for all active companies in the database on server startup.
    Runs in parallel using a bounded ThreadPoolExecutor (max 3 worker threads).
    """
    db = SessionLocal()
    try:
        companies = db.query(Company).all()
        company_ids = [str(c.company_id) for c in companies]

        if not company_ids:
            print("[Pre-Compute Worker] No active companies to pre-warm.")
            return

        print(f"[Pre-Compute Worker] Starting server startup pre-warm for {len(company_ids)} active companies (max_workers=3)...")
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            list(executor.map(precompute_company_workspace, company_ids))
            
        print("[Pre-Compute Worker] All existing companies successfully pre-warmed!")
    except Exception as e:
        print(f"[Pre-Compute Worker] Error in startup pre-warm: {e}")
    finally:
        db.close()

def trigger_startup_precompute():
    """
    Launches server startup pre-computation in a daemon background thread.
    """
    thread = threading.Thread(
        target=precompute_all_existing_companies,
        daemon=True
    )
    thread.start()
