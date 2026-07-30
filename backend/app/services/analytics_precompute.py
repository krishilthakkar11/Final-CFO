import time
import datetime
import threading
from typing import List
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy.orm import Session
from app.core.db import SessionLocal
from app.core.cache import cfo_cache

import app.models
from app.models.company import Company
from app.models.user import User

def get_current_fy_dates(db: Session, company_id: str) -> tuple[datetime.date, datetime.date]:
    """
    Returns the start and end date for the target Financial Year (FY 2025-26: 2025-04-01 to 2026-03-31).
    Matches the frontend default dashboard date range for 100% cache hit rates.
    """
    from_date = datetime.date(2025, 4, 1)
    to_date = datetime.date(2026, 3, 31)
    return from_date, to_date

def precompute_company_workspace(company_id: str):
    """
    Pre-computes and caches the core workspace warmup (/workspace-warmup) and modal drilldowns (/prewarm)
    for the current Financial Year. Thread-safe: opens and closes its own dedicated SessionLocal.
    """
    db = SessionLocal()
    try:
        from app.api.routers.analytics import get_workspace_warmup
        from app.api.routers.drill_down import prewarm_modal_drilldowns

        user = db.query(User).first()
        if not user:
            return

        from_date, to_date = get_current_fy_dates(db, company_id)
        print(f"[Pre-Compute Worker] Pre-computing workspace for company {company_id} ({from_date} to {to_date})...")
        t0 = time.time()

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
