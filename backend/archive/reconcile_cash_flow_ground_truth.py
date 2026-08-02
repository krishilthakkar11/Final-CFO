"""
Ground-Truth Cash Flow Reconciliation

This script settles "who is right" disputes between CFO Lens and Tally's
Cash Flow report, by checking against a THIRD, independent source of truth:
the actual change in Bank + Cash-in-Hand ledger closing balances over the
period.

Why this is definitive:
    Bank/Cash closing balance movement = opening balance + (money in) - (money out)
This is arithmetic fact, derived the same way for every ledger regardless of
voucher type or categorization. It doesn't depend on how a voucher was
labeled (Contra/Payment/Journal), so it can't inherit either system's
categorization bugs. If CFO Lens's net_flow matches this movement, CFO Lens
is correct. If it doesn't, investigate further.

Usage:
    python reconcile_cash_flow_ground_truth.py "Aamrapali" 2025-04-01 2025-09-30
    python reconcile_cash_flow_ground_truth.py "Aamrapali" 2025-04-01 2026-03-31

If no dates given, defaults to the full FY containing today's date.
"""
import os
import sys
import datetime
from sqlalchemy import text

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.db import SessionLocal
from app.services.analytics_service import analytics_service

# Import all models so SQLAlchemy mappers initialize correctly
from app.models.company import Company
from app.models.tally_log import TallyXmlLog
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


def find_company(db, name_fragment: str):
    matches = db.query(Company).filter(Company.name.ilike(f"%{name_fragment}%")).all()
    if not matches:
        print(f"No company found matching '{name_fragment}'. Available companies:")
        for c in db.query(Company).all():
            print(f"  - {c.name}")
        sys.exit(1)
    if len(matches) > 1:
        print(f"Multiple companies match '{name_fragment}':")
        for c in matches:
            print(f"  - {c.name}  (id={c.company_id})")
        sys.exit(1)
    return matches[0]


def reconcile(db, company_id: str, from_date: datetime.date, to_date: datetime.date):
    # 1. Resolve the exact same Bank+Cash ledger set the cash flow query uses
    cash_bank_ledgers = analytics_service.get_group_ledgers(
        db, company_id, ["Bank Accounts", "Cash-in-Hand", "Bank OD A/c"]
    )
    if not cash_bank_ledgers:
        print("No Bank/Cash/OD ledgers found for this company.")
        return

    print(f"Bank/Cash/OD ledgers included ({len(cash_bank_ledgers)}):")
    for l in cash_bank_ledgers:
        print(f"  - {l}")
    print()

    # 2. GROUND TRUTH: actual closing balance movement over the period.
    #    get_ledger_balance treats Bank/Cash as real (balance-sheet) accounts,
    #    so it returns the true cumulative closing balance as of a date —
    #    independent of voucher_type labeling entirely.
    opening_balance = analytics_service.get_ledger_balance(
        db, company_id, cash_bank_ledgers, from_date - datetime.timedelta(days=1)
    )
    closing_balance = analytics_service.get_ledger_balance(
        db, company_id, cash_bank_ledgers, to_date
    )
    ground_truth_net_flow = closing_balance - opening_balance

    # 3. CFO Lens's reported net flow for the same period (existing method)
    cfo_lens = analytics_service.get_cash_flow(db, company_id, from_date, to_date)

    print("=" * 70)
    print(f"PERIOD: {from_date} to {to_date}")
    print("=" * 70)
    print(f"Opening Bank+Cash balance ({from_date - datetime.timedelta(days=1)}): "
          f"{opening_balance:,.2f}")
    print(f"Closing Bank+Cash balance ({to_date}):                 "
          f"{closing_balance:,.2f}")
    print("-" * 70)
    print(f"GROUND TRUTH net flow (closing - opening):    {ground_truth_net_flow:,.2f}")
    print(f"CFO LENS reported net flow:                   {cfo_lens['net_flow']:,.2f}")
    print(f"  (CFO Lens inflow:  {cfo_lens['inflow']:,.2f})")
    print(f"  (CFO Lens outflow: {cfo_lens['outflow']:,.2f})")
    print("-" * 70)

    diff = cfo_lens['net_flow'] - ground_truth_net_flow
    if abs(diff) < 0.01:
        print("RESULT: MATCH. CFO Lens's net cash flow ties exactly to the actual")
        print("        change in bank/cash balances. CFO Lens is correct for this period.")
    else:
        print(f"RESULT: MISMATCH of {diff:,.2f}.")
        print("        CFO Lens's net flow does NOT tie to the real balance movement.")
        print("        This means there IS a genuine calculation gap to investigate —")
        print("        separate from any question of whether Tally's report agrees.")
    print("=" * 70)

    return {
        "ground_truth_net_flow": ground_truth_net_flow,
        "cfo_lens_net_flow": cfo_lens["net_flow"],
        "diff": diff,
    }


def default_fy_bounds(today: datetime.date):
    if today.month >= 4:
        start = datetime.date(today.year, 4, 1)
        end = datetime.date(today.year + 1, 3, 31)
    else:
        start = datetime.date(today.year - 1, 4, 1)
        end = datetime.date(today.year, 3, 31)
    return start, end


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python reconcile_cash_flow_ground_truth.py <company_name_fragment> [from_date YYYY-MM-DD] [to_date YYYY-MM-DD]")
        sys.exit(1)

    name_fragment = sys.argv[1]

    if len(sys.argv) >= 4:
        from_date = datetime.datetime.strptime(sys.argv[2], "%Y-%m-%d").date()
        to_date = datetime.datetime.strptime(sys.argv[3], "%Y-%m-%d").date()
    else:
        from_date, to_date = default_fy_bounds(datetime.date.today())
        print(f"No dates given — defaulting to current FY: {from_date} to {to_date}\n")

    db = SessionLocal()
    try:
        company = find_company(db, name_fragment)
        print(f"Company: {company.name}  (id={company.company_id})\n")
        reconcile(db, company.company_id, from_date, to_date)
    finally:
        db.close()