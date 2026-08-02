from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from typing import List, Dict, Any, Annotated
import datetime
from pydantic import BaseModel, Field

from app.core.db import get_db
from app.services.analytics_service import analytics_service
from app.models.company import Company
from app.api.deps import get_current_user
from app.models.user import User
from app.models.user_company import UserCompanyAssociation

# Load all database models to satisfy registry mapper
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
from app.models.tally_log import TallyXmlLog

router = APIRouter()


# --- Pydantic Schemas ---

class CompanyResponse(BaseModel):
    company_id: str
    name: str
    start_date: str | None = None
    end_date: str | None = None
    last_sync_time: str | None = None
    latest_voucher_date: str | None = None
    has_gst: bool = False
    has_stock: bool = False
    is_integrated: bool = True

class LedgerBreakdownEntry(BaseModel):
    ledger_name: str
    group_name: str
    is_group: bool = False
    net_transactions: float
    closing_balance: float

class VoucherEntry(BaseModel):
    voucher_id: str
    date: str
    voucher_type: str
    voucher_number: str | None = None
    party_name: str | None = None
    debit_amount: float
    credit_amount: float

class MonthlySummaryEntry(BaseModel):
    month_name: str
    month_year: int
    from_date: str
    to_date: str
    net_transactions: float
    closing_balance: float

class LedgerMonthlySummaryResponse(BaseModel):
    ledger_name: str
    opening_balance: float
    monthly_breakdown: List[MonthlySummaryEntry]

class PartyBalance(BaseModel):
    party_name: str
    closing_balance: float
    balance_type: str  # "Dr" or "Cr"

class BankAccountEntry(BaseModel):
    ledger_name: str
    closing_balance: float
    balance_type: str  # "Dr" or "Cr"

class InventoryDetailsResponse(BaseModel):
    closing_stock: float
    outwards: float

class MonthlyCashFlow(BaseModel):
    month: str
    inflow: float
    outflow: float
    net: float


class CashFlowBreakdownEntry(BaseModel):
    name: str
    is_group: bool
    inflow: float
    outflow: float
    net_flow: float


class LedgerCashFlowMonthlyEntry(BaseModel):
    month_name: str
    month_year: int
    from_date: str
    to_date: str
    inflow: float
    outflow: float
    net_flow: float


class LedgerCashFlowMonthlyResponse(BaseModel):
    ledger_name: str
    monthly_breakdown: List[LedgerCashFlowMonthlyEntry]


class DebtorPaymentPerformanceEntry(BaseModel):
    name: str
    closing_balance: float
    credit_sales: float
    receivable_days: float | None


class BalanceSheetSectionEntry(BaseModel):
    name: str
    is_group: bool
    closing_balance: float


class BalanceSheetGroupEntry(BaseModel):
    name: str
    total_value: float
    entries: List[BalanceSheetSectionEntry]


class BalanceSheetPLDetails(BaseModel):
    opening_balance: float
    current_period: float
    less_transferred: float
    closing_balance: float


class BalanceSheetResponse(BaseModel):
    liabilities: List[BalanceSheetGroupEntry]
    assets: List[BalanceSheetGroupEntry]
    pl_details: BalanceSheetPLDetails
    total_liabilities: float
    total_assets: float


class ProfitLossSectionEntry(BaseModel):
    name: str
    is_group: bool
    closing_balance: float


class ProfitLossGroupEntry(BaseModel):
    name: str
    total_value: float
    entries: List[ProfitLossSectionEntry]


class ProfitLossBreakdownResponse(BaseModel):
    opening_stock: ProfitLossGroupEntry
    closing_stock: ProfitLossGroupEntry
    purchase_accounts: ProfitLossGroupEntry
    sales_accounts: ProfitLossGroupEntry
    direct_expenses: ProfitLossGroupEntry
    direct_incomes: ProfitLossGroupEntry
    indirect_expenses: ProfitLossGroupEntry
    indirect_incomes: ProfitLossGroupEntry
    gross_profit: float
    net_profit: float



# --- Helper ---

def validate_company(db: Session, company_id: str, current_user: User):
    company = db.query(Company).filter(Company.company_id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found."
        )
    
    # Enforce company scoping: viewer role must be associated with the company
    if current_user.role != "admin":
        is_assoc = db.query(UserCompanyAssociation).filter(
            UserCompanyAssociation.user_id == current_user.user_id,
            UserCompanyAssociation.company_id == company_id
        ).first()
        if not is_assoc:
            # 404 security cloaking to prevent leaking information
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company not found."
            )
    return company


from app.core.cache import cache_response

# --- Endpoints ---

@router.get("/companies", response_model=List[CompanyResponse])
def list_companies(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """List all synced companies associated with the logged-in user."""
    if current_user.role == "admin":
        companies = db.query(Company).order_by(Company.name).all()
    else:
        companies = db.query(Company).join(
            UserCompanyAssociation,
            Company.company_id == UserCompanyAssociation.company_id
        ).filter(
            UserCompanyAssociation.user_id == current_user.user_id
        ).order_by(Company.name).all()
        
    # Batch query max voucher dates for all companies
    max_vch_rows = db.execute(text("SELECT company_id, MAX(date) FROM vouchers GROUP BY company_id")).fetchall()
    max_vch_map = {str(r[0]): r[1] for r in max_vch_rows}

    return [
        CompanyResponse(
            company_id=str(c.company_id),
            name=c.name,
            start_date=c.start_date.isoformat() if c.start_date else None,
            end_date=c.end_date.isoformat() if c.end_date else None,
            last_sync_time=c.last_sync_time.isoformat() if c.last_sync_time else None,
            latest_voucher_date=max_vch_map.get(str(c.company_id)).isoformat() if max_vch_map.get(str(c.company_id)) else None,
            has_gst=c.has_gst or False,
            has_stock=c.has_stock or False,
            is_integrated=c.is_integrated if c.is_integrated is not None else True,
        )
        for c in companies
    ]


@router.get("/group-breakdown", response_model=List[LedgerBreakdownEntry])
@cache_response()
def get_group_breakdown(
    company_id: str,
    group_name: str,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    from_date: datetime.date | None = None,
    include_zero_balance: bool = False,
):
    """
    Given a parent group name (e.g. 'Current Assets'), returns direct child subgroups and child ledgers
    with their Net Transactions and Closing Balance for the period.
    Batch single-pass movement and balance design.
    """
    validate_company(db, company_id, current_user)

    if from_date is None:
        if to_date.month in (1, 2, 3):
            fy_start_year = to_date.year - 1
        else:
            fy_start_year = to_date.year
        from_date = datetime.date(fy_start_year, 4, 1)

    # 1. Find direct subgroups and direct ledgers (case-insensitive for Tally capitalization variations)
    import re
    clean_group_name = re.sub(r"\s+", " ", group_name).strip()

    subgroups = db.query(Group).filter(
        Group.company_id == company_id,
        func.lower(Group.parent_name) == func.lower(clean_group_name),
        Group.is_deleted == False
    ).all()

    ledgers = db.query(Ledger).filter(
        Ledger.company_id == company_id,
        func.lower(Ledger.group_name) == func.lower(clean_group_name),
        Ledger.is_deleted == False
    ).all()

    # Fallback if group_name is a hyphenated URL slug or has double space variations and initial search returned 0 records
    if not subgroups and not ledgers:
        normalized_name = re.sub(r"[-\s]+", " ", group_name).strip()
        subgroups = db.query(Group).filter(
            Group.company_id == company_id,
            func.lower(func.regexp_replace(Group.parent_name, r'[-\s]+', ' ', 'g')) == func.lower(normalized_name),
            Group.is_deleted == False
        ).all()
        ledgers = db.query(Ledger).filter(
            Ledger.company_id == company_id,
            func.lower(func.regexp_replace(Ledger.group_name, r'[-\s]+', ' ', 'g')) == func.lower(normalized_name),
            Ledger.is_deleted == False
        ).all()
        if subgroups or ledgers:
            group_name = normalized_name

    subgroup_names = [sg.name for sg in subgroups]
    direct_ledger_names = [lg.name for lg in ledgers]

    # 2. Batch map all subgroup names to their child ledgers in 1 query
    sg_ledger_map = {sg: set() for sg in subgroup_names}
    if subgroup_names:
        sql_sg_map = """
        WITH RECURSIVE cat_tree AS (
            SELECT name AS root_sg, name AS group_name
            FROM groups
            WHERE company_id = :company_id AND name = ANY(:sg_names) AND is_deleted = FALSE
            UNION ALL
            SELECT ct.root_sg, g.name AS group_name
            FROM groups g
            JOIN cat_tree ct ON LOWER(g.parent_name) = LOWER(ct.group_name)
            WHERE g.company_id = :company_id AND g.is_deleted = FALSE
        )
        SELECT ct.root_sg, l.name
        FROM ledgers l
        JOIN cat_tree ct ON LOWER(l.group_name) = LOWER(ct.group_name)
        WHERE l.company_id = :company_id AND l.is_deleted = FALSE;
        """
        rows = db.execute(text(sql_sg_map), {
            "company_id": company_id,
            "sg_names": subgroup_names
        }).fetchall()
        for root_sg, l_name in rows:
            if root_sg in sg_ledger_map:
                sg_ledger_map[root_sg].add(l_name)

    all_needed_ledgers = set(direct_ledger_names)
    for sg_leds in sg_ledger_map.values():
        all_needed_ledgers.update(sg_leds)

    # 3. Batch query movements and closing balances for all needed ledgers
    mv_map = {}
    if all_needed_ledgers:
        from app.services.analytics_service import EXCLUDED_VOUCHER_TYPES
        sql_mv = """
        SELECT le.ledger_name,
               COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END), 0) AS total_debit,
               COALESCE(SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END), 0) AS total_credit
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id 
          AND le.ledger_name = ANY(:ledger_names)
          AND v.date >= :from_date AND v.date <= :to_date
          AND NOT (v.voucher_type = ANY(:excluded_types))
        GROUP BY le.ledger_name;
        """
        mv_rows = db.execute(text(sql_mv), {
            "company_id": company_id,
            "ledger_names": list(all_needed_ledgers),
            "from_date": from_date,
            "to_date": to_date,
            "excluded_types": EXCLUDED_VOUCHER_TYPES
        }).fetchall()
        mv_map = {r[0]: (float(r[1]), float(r[2])) for r in mv_rows}

    # Batch compute closing balances for all subgroup ledger sets
    company = db.query(Company).filter(Company.company_id == company_id).first()
    is_integrated = company.is_integrated if company and company.is_integrated is not None else True

    PL_GROUP_NAMES = {"sales accounts", "purchase accounts", "direct expenses", "direct incomes", "indirect expenses", "indirect incomes"}
    is_pl_context = group_name.lower() in PL_GROUP_NAMES

    # 4. Process subgroups
    results = []
    for sg in subgroups:
        sg_leds = list(sg_ledger_map.get(sg.name, set()))
        if sg.name == "Stock-in-Hand":
            if is_integrated:
                closing_bal = analytics_service.get_stock_items_balance(db, company_id, to_date)
            else:
                closing_bal = analytics_service.get_ledger_balance(db, company_id, sg_leds, to_date, from_date) if sg_leds else 0.0
            net_tx = 0.0
        else:
            deb = sum(mv_map.get(l, (0.0, 0.0))[0] for l in sg_leds) if sg_leds else 0.0
            cred = sum(mv_map.get(l, (0.0, 0.0))[1] for l in sg_leds) if sg_leds else 0.0
            net_tx = deb - cred
            if is_pl_context:
                closing_bal = net_tx
            else:
                closing_bal = analytics_service.get_ledger_balance(db, company_id, sg_leds, to_date, from_date) if sg_leds else 0.0
        
        results.append(
            LedgerBreakdownEntry(
                ledger_name=sg.name,
                group_name=group_name,
                is_group=True,
                net_transactions=net_tx,
                closing_balance=closing_bal
            )
        )


    # 5. Process direct child ledgers
    if direct_ledger_names:
        direct_balances = analytics_service.get_batch_ledger_balances(db, company_id, direct_ledger_names, to_date, from_date)
        for lg in ledgers:
            if group_name == "Stock-in-Hand":
                if is_integrated:
                    closing_bal = analytics_service.get_stock_items_balance(db, company_id, to_date)
                else:
                    closing_bal = direct_balances.get(lg.name, 0.0)
                net_tx = 0.0
            elif lg.name in ("Sales Bills to Make", "Purchase Bills to Come"):
                closing_bal = direct_balances.get(lg.name, 0.0)
                start_bal = analytics_service.get_ledger_balance(db, company_id, [lg.name], from_date - datetime.timedelta(days=1))
                net_tx = closing_bal - start_bal
            else:
                deb, cred = mv_map.get(lg.name, (0.0, 0.0))
                net_tx = deb - cred
                if is_pl_context:
                    closing_bal = net_tx
                else:
                    closing_bal = direct_balances.get(lg.name, 0.0)

            results.append(
                LedgerBreakdownEntry(
                    ledger_name=lg.name,
                    group_name=group_name,
                    is_group=False,
                    net_transactions=net_tx,
                    closing_balance=closing_bal
                )
            )

    if not include_zero_balance:
        results = [
            r for r in results
            if abs(r.net_transactions) >= 0.001 or abs(r.closing_balance) >= 0.001 or r.ledger_name == "Stock-in-Hand"
        ]

    results.sort(key=lambda x: (not x.is_group, -abs(x.closing_balance)))
    return results


@router.get("/ledger-monthly-summary", response_model=LedgerMonthlySummaryResponse)
def get_ledger_monthly_summary(
    company_id: str,
    ledger_name: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns the month-by-month summary (Nett Transactions and Closing Balance) for a ledger.
    """
    validate_company(db, company_id, current_user)

    # 1. Get ledger info
    ledger = db.query(Ledger).filter(
        Ledger.company_id == company_id,
        Ledger.name == ledger_name,
        Ledger.is_deleted == False
    ).first()
    if not ledger:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ledger with name '{ledger_name}' not found."
        )

    # 2. Get initial opening balance of the ledger using analytics_service to avoid double counting
    day_before = from_date - datetime.timedelta(days=1)
    range_opening_balance = analytics_service.get_ledger_balance(
        db, company_id, [ledger_name], day_before, from_date
    )

    # 4. Generate months list
    months_list = []
    curr = from_date.replace(day=1)
    while curr <= to_date:
        next_month = curr.replace(day=28) + datetime.timedelta(days=4)
        last_day = next_month - datetime.timedelta(days=next_month.day)
        months_list.append((max(curr, from_date), min(last_day, to_date)))
        curr = next_month.replace(day=1)

    # 5. For each month, compute Nett Transactions and Closing Balance
    monthly_breakdown = []
    running_balance = range_opening_balance

    for m_start, m_end in months_list:
        # Nett transactions inside this month
        net_tx_sql = """
        SELECT COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END), 0)
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND le.ledger_name = :ledger_name
          AND v.date >= :m_start
          AND v.date <= :m_end
        """
        net_tx = db.execute(text(net_tx_sql), {
            "company_id": company_id,
            "ledger_name": ledger_name,
            "m_start": m_start,
            "m_end": m_end
        }).scalar() or 0.0

        # Update running balance
        running_balance += float(net_tx)

        monthly_breakdown.append(
            MonthlySummaryEntry(
                month_name=m_start.strftime("%B"),
                month_year=m_start.year,
                from_date=m_start.isoformat(),
                to_date=m_end.isoformat(),
                net_transactions=float(net_tx),
                closing_balance=running_balance
            )
        )

    return LedgerMonthlySummaryResponse(
        ledger_name=ledger_name,
        opening_balance=range_opening_balance,
        monthly_breakdown=monthly_breakdown
    )


@router.get("/ledger-vouchers", response_model=List[VoucherEntry])
def get_ledger_vouchers(
    company_id: str,
    ledger_name: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns all vouchers touching a specific ledger within the period.
    """
    validate_company(db, company_id, current_user)

    sql = """
    SELECT 
        v.voucher_id::text,
        v.date::text,
        v.voucher_type,
        v.voucher_number,
        COALESCE(
            (
                SELECT opp.ledger_name 
                FROM ledger_entries opp 
                WHERE opp.voucher_id = v.voucher_id 
                  AND opp.ledger_name != le.ledger_name
                  AND opp.is_debit != le.is_debit
                ORDER BY opp.amount DESC
                LIMIT 1
            ),
            (
                SELECT opp.ledger_name 
                FROM ledger_entries opp 
                WHERE opp.voucher_id = v.voucher_id 
                  AND opp.ledger_name != le.ledger_name
                ORDER BY opp.amount DESC
                LIMIT 1
            ),
            v.party_ledger_name
        ) AS particulars,
        CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END AS debit_amount,
        CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END AS credit_amount
    FROM ledger_entries le
    JOIN vouchers v ON le.voucher_id = v.voucher_id
    WHERE le.company_id = :company_id
      AND le.ledger_name = :ledger_name
      AND v.date >= :from_date
      AND v.date <= :to_date
    ORDER BY v.date DESC, v.voucher_number;
    """
    result = db.execute(text(sql), {
        "company_id": company_id,
        "ledger_name": ledger_name,
        "from_date": from_date,
        "to_date": to_date,
    }).fetchall()

    return [
        VoucherEntry(
            voucher_id=r[0],
            date=r[1],
            voucher_type=r[2],
            voucher_number=r[3],
            party_name=r[4],
            debit_amount=float(r[5]),
            credit_amount=float(r[6]),
        )
        for r in result
    ]


@router.get("/receivables-payables", response_model=Dict[str, List[PartyBalance]])
def get_receivables_payables(
    company_id: str,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns Sundry Debtors and Sundry Creditors with individual party balances.
    """
    validate_company(db, company_id, current_user)

    def get_party_balances(group_name: str) -> List[PartyBalance]:
        ledger_names = analytics_service.get_group_ledgers(db, company_id, [group_name])
        if not ledger_names:
            return []

        sql = """
        SELECT 
            l.name,
            COALESCE(
                CASE WHEN l.is_deemed_positive THEN l.opening_balance ELSE -l.opening_balance END, 0
            ) + COALESCE((
                SELECT SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
                FROM ledger_entries le
                JOIN vouchers v ON le.voucher_id = v.voucher_id
                WHERE le.company_id = :company_id 
                  AND le.ledger_name = l.name
                  AND v.date <= :to_date
            ), 0) AS closing_balance
        FROM ledgers l
        WHERE l.company_id = :company_id 
          AND l.name = ANY(:ledger_names) 
          AND l.is_deleted = FALSE
        ORDER BY ABS(COALESCE(
            CASE WHEN l.is_deemed_positive THEN l.opening_balance ELSE -l.opening_balance END, 0
        ) + COALESCE((
            SELECT SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
            FROM ledger_entries le
            JOIN vouchers v ON le.voucher_id = v.voucher_id
            WHERE le.company_id = :company_id 
              AND le.ledger_name = l.name
              AND v.date <= :to_date
        ), 0)) DESC;
        """
        result = db.execute(text(sql), {
            "company_id": company_id,
            "ledger_names": ledger_names,
            "to_date": to_date,
        }).fetchall()

        return [
            PartyBalance(
                party_name=r[0],
                closing_balance=abs(float(r[1])),
                balance_type="Dr" if float(r[1]) >= 0 else "Cr",
            )
            for r in result
        ]

    return {
        "debtors": get_party_balances("Sundry Debtors"),
        "creditors": get_party_balances("Sundry Creditors"),
    }


@router.get("/bank-accounts", response_model=List[BankAccountEntry])
def get_bank_accounts(
    company_id: str,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns each bank account and cash-in-hand ledger with its closing balance.
    """
    validate_company(db, company_id, current_user)

    ledger_names = analytics_service.get_group_ledgers(
        db, company_id, ["Bank Accounts", "Cash-in-Hand"]
    )
    if not ledger_names:
        return []

    sql = """
    SELECT 
        l.name,
        COALESCE(
            CASE WHEN l.is_deemed_positive THEN l.opening_balance ELSE -l.opening_balance END, 0
        ) + COALESCE((
            SELECT SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
            FROM ledger_entries le
            JOIN vouchers v ON le.voucher_id = v.voucher_id
            WHERE le.company_id = :company_id 
              AND le.ledger_name = l.name
              AND v.date <= :to_date
        ), 0) AS closing_balance
    FROM ledgers l
    WHERE l.company_id = :company_id 
      AND l.name = ANY(:ledger_names) 
      AND l.is_deleted = FALSE
    ORDER BY l.name;
    """
    result = db.execute(text(sql), {
        "company_id": company_id,
        "ledger_names": ledger_names,
        "to_date": to_date,
    }).fetchall()

    return [
        BankAccountEntry(
            ledger_name=r[0],
            closing_balance=abs(float(r[1])),
            balance_type="Dr" if float(r[1]) >= 0 else "Cr",
        )
        for r in result
    ]


@router.get("/inventory-details", response_model=InventoryDetailsResponse)
def get_inventory_details(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns closing stock value and total outwards value for the period.
    """
    validate_company(db, company_id, current_user)

    stock_ledgers = analytics_service.get_group_ledgers(db, company_id, ["Stock-in-Hand"])
    closing_stock = analytics_service.get_ledger_balance(db, company_id, stock_ledgers, to_date)

    # Outwards = total stock consumed/sold in the period
    sql = """
    SELECT COALESCE(SUM(se.amount), 0)
    FROM stock_entries se
    JOIN vouchers v ON se.voucher_id = v.voucher_id
    WHERE se.company_id = :company_id
      AND v.date >= :from_date
      AND v.date <= :to_date
      AND v.voucher_type IN ('Sales', 'Delivery Note', 'Credit Note');
    """
    outwards = float(db.execute(text(sql), {
        "company_id": company_id,
        "from_date": from_date,
        "to_date": to_date,
    }).scalar() or 0.0)

    return InventoryDetailsResponse(
        closing_stock=abs(closing_stock),
        outwards=abs(outwards),
    )


@router.get("/cash-flow-monthly", response_model=List[MonthlyCashFlow])
def get_cash_flow_monthly(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns month-by-month cash inflow/outflow for trend visualization.
    """
    validate_company(db, company_id, current_user)

    cash_bank_ledgers = analytics_service.get_group_ledgers(
        db, company_id, ["Bank Accounts", "Cash-in-Hand", "Bank OD A/c"]
    )
    if not cash_bank_ledgers:
        return []

    sql = """
    WITH internal_transfers AS (
        SELECT le.voucher_id
        FROM ledger_entries le
        WHERE le.company_id = :company_id
        GROUP BY le.voucher_id
        HAVING COUNT(CASE WHEN le.ledger_name NOT IN (
            SELECT name FROM ledgers 
            WHERE company_id = :company_id 
              AND LOWER(group_name) IN ('bank accounts', 'cash-in-hand', 'bank od a/c')
        ) THEN 1 END) = 0
    )
    SELECT 
        TO_CHAR(v.date, 'YYYY-MM') AS month,
        COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END), 0) AS inflow,
        COALESCE(SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END), 0) AS outflow
    FROM ledger_entries le
    JOIN vouchers v ON le.voucher_id = v.voucher_id
    WHERE le.company_id = :company_id
      AND le.ledger_name = ANY(:ledger_names)
      AND le.voucher_id NOT IN (SELECT voucher_id FROM internal_transfers)
      AND v.date >= :from_date
      AND v.date <= :to_date
    GROUP BY month
    ORDER BY month ASC;
    """
    result = db.execute(text(sql), {
        "company_id": company_id,
        "ledger_names": cash_bank_ledgers,
        "from_date": from_date,
        "to_date": to_date,
    }).fetchall()

    return [
        MonthlyCashFlow(
            month=r[0],
            inflow=float(r[1]),
            outflow=float(r[2]),
            net=float(r[1]) - float(r[2]),
        )
        for r in result
    ]


@router.get("/cash-flow-breakdown", response_model=List[CashFlowBreakdownEntry])
def get_cash_flow_breakdown(
    company_id: str,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    group_name: str | None = None,
    from_date: datetime.date | None = None,
    include_zero_balance: bool = False,
):
    """
    Returns the cash flow breakdown (inflow, outflow, net_flow) of subgroups and ledgers under `group_name`.
    If `group_name` is None or 'Primary' or empty, returns the top-level groups.
    """
    validate_company(db, company_id, current_user)

    if from_date is None:
        # Determine the financial year start date containing to_date
        if to_date.month in (1, 2, 3):
            fy_start_year = to_date.year - 1
        else:
            fy_start_year = to_date.year
        from_date = datetime.date(fy_start_year, 4, 1)

    # 1. Fetch all subgroups and child ledgers
    if not group_name or group_name == "Primary":
        subgroups = db.query(Group).filter(
            Group.company_id == company_id,
            (Group.parent_name == "Primary") | (Group.parent_name == None) | (Group.parent_name == ""),
            Group.is_deleted == False
        ).all()
        ledgers = db.query(Ledger).filter(
            Ledger.company_id == company_id,
            (Ledger.group_name == "Primary") | (Ledger.group_name == None) | (Ledger.group_name == ""),
            Ledger.is_deleted == False
        ).all()
    else:
        subgroups = db.query(Group).filter(
            Group.company_id == company_id,
            Group.parent_name == group_name,
            Group.is_deleted == False
        ).all()
        ledgers = db.query(Ledger).filter(
            Ledger.company_id == company_id,
            Ledger.group_name == group_name,
            Ledger.is_deleted == False
        ).all()

    # 2. Query all ledger-level flows for this period
    flow_sql = """
    WITH RECURSIVE cash_bank_ledgers AS (
        SELECT name FROM ledgers 
        WHERE company_id = :company_id 
          AND group_name IN ('Bank Accounts', 'Cash-in-Hand', 'Bank OD A/c')
          AND is_deleted = FALSE
    ),
    internal_transfers AS (
        SELECT le.voucher_id
        FROM ledger_entries le
        WHERE le.company_id = :company_id
        GROUP BY le.voucher_id
        HAVING COUNT(CASE WHEN le.ledger_name NOT IN (SELECT name FROM cash_bank_ledgers) THEN 1 END) = 0
    ),
    cash_flow_vouchers AS (
        SELECT DISTINCT le.voucher_id
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND le.ledger_name IN (SELECT name FROM cash_bank_ledgers)
          AND le.voucher_id NOT IN (SELECT voucher_id FROM internal_transfers)
          AND v.date >= :from_date
          AND v.date <= :to_date
    )
    SELECT 
        le.ledger_name,
        SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END) AS inflow,
        SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END) AS outflow
    FROM ledger_entries le
    JOIN cash_flow_vouchers cfv ON le.voucher_id = cfv.voucher_id
    WHERE le.ledger_name NOT IN (SELECT name FROM cash_bank_ledgers)
    GROUP BY le.ledger_name;
    """
    flow_rows = db.execute(text(flow_sql), {
        "company_id": company_id,
        "from_date": from_date,
        "to_date": to_date
    }).fetchall()
    
    ledger_flows = {r[0]: {"inflow": float(r[1]), "outflow": float(r[2])} for r in flow_rows}

    results = []

    # 3. Process subgroups
    for sg in subgroups:
        # Resolve all recursive ledgers under this subgroup
        sg_ledgers = analytics_service.get_group_ledgers(db, company_id, [sg.name])
        inflow = sum(ledger_flows.get(l, {}).get("inflow", 0.0) for l in sg_ledgers)
        outflow = sum(ledger_flows.get(l, {}).get("outflow", 0.0) for l in sg_ledgers)
        net_flow = inflow - outflow
        
        results.append(
            CashFlowBreakdownEntry(
                name=sg.name,
                is_group=True,
                inflow=inflow,
                outflow=outflow,
                net_flow=net_flow
            )
        )

    # 4. Process ledgers
    for l in ledgers:
        flow = ledger_flows.get(l.name, {"inflow": 0.0, "outflow": 0.0})
        inflow = flow["inflow"]
        outflow = flow["outflow"]
        net_flow = inflow - outflow
        
        results.append(
            CashFlowBreakdownEntry(
                name=l.name,
                is_group=False,
                inflow=inflow,
                outflow=outflow,
                net_flow=net_flow
            )
        )

    if not include_zero_balance:
        results = [
            r for r in results
            if abs(r.inflow) >= 0.001 or abs(r.outflow) >= 0.001 or abs(r.net_flow) >= 0.001
        ]

    results.sort(key=lambda x: x.name)
    return results


@router.get("/ledger-cash-flow-monthly", response_model=LedgerCashFlowMonthlyResponse)
def get_ledger_cash_flow_monthly(
    company_id: str,
    ledger_name: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns month-by-month cash inflow/outflow for a specific ledger.
    """
    validate_company(db, company_id, current_user)

    # 1. Fetch cash/bank ledgers
    cash_bank_ledgers = analytics_service.get_group_ledgers(
        db, company_id, ["Bank Accounts", "Cash-in-Hand", "Bank OD A/c"]
    )
    if not cash_bank_ledgers:
        return LedgerCashFlowMonthlyResponse(ledger_name=ledger_name, monthly_breakdown=[])

    # 2. Query monthly cash flow for this specific ledger
    sql = """
    WITH RECURSIVE cash_bank_ledgers AS (
        SELECT name FROM ledgers 
        WHERE company_id = :company_id 
          AND group_name IN ('Bank Accounts', 'Cash-in-Hand', 'Bank OD A/c')
          AND is_deleted = FALSE
    ),
    internal_transfers AS (
        SELECT le.voucher_id
        FROM ledger_entries le
        WHERE le.company_id = :company_id
        GROUP BY le.voucher_id
        HAVING COUNT(CASE WHEN le.ledger_name NOT IN (SELECT name FROM cash_bank_ledgers) THEN 1 END) = 0
    ),
    cash_flow_vouchers AS (
        SELECT DISTINCT le.voucher_id
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND le.ledger_name IN (SELECT name FROM cash_bank_ledgers)
          AND le.voucher_id NOT IN (SELECT voucher_id FROM internal_transfers)
          AND v.date >= :from_date
          AND v.date <= :to_date
    )
    SELECT 
        TO_CHAR(v.date, 'YYYY-MM') AS month,
        SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END) AS inflow,
        SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END) AS outflow
    FROM ledger_entries le
    JOIN vouchers v ON le.voucher_id = v.voucher_id
    JOIN cash_flow_vouchers cfv ON le.voucher_id = cfv.voucher_id
    WHERE le.ledger_name = :ledger_name
    GROUP BY month
    ORDER BY month ASC;
    """
    result = db.execute(text(sql), {
        "company_id": company_id,
        "ledger_name": ledger_name,
        "from_date": from_date,
        "to_date": to_date,
    }).fetchall()

    monthly_breakdown = []
    for r in result:
        month_str = r[0]
        year = int(month_str.split('-')[0])
        month_num = int(month_str.split('-')[1])
        
        start_date = datetime.date(year, month_num, 1)
        if month_num == 12:
            end_date = datetime.date(year + 1, 1, 1) - datetime.timedelta(days=1)
        else:
            end_date = datetime.date(year, month_num + 1, 1) - datetime.timedelta(days=1)
            
        month_name = start_date.strftime("%B")
        
        inflow = float(r[1])
        outflow = float(r[2])
        net_flow = inflow - outflow
        
        monthly_breakdown.append(
            LedgerCashFlowMonthlyEntry(
                month_name=month_name,
                month_year=year,
                from_date=start_date.isoformat(),
                to_date=end_date.isoformat(),
                inflow=inflow,
                outflow=outflow,
                net_flow=net_flow
            )
        )

    return LedgerCashFlowMonthlyResponse(
        ledger_name=ledger_name,
        monthly_breakdown=monthly_breakdown
    )


@router.get("/receivables-payment-performance", response_model=List[DebtorPaymentPerformanceEntry])
def get_receivables_payment_performance(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns the Group Payment Performance breakdown for all Sundry Debtors.
    """
    validate_company(db, company_id, current_user)

    # 1. Resolve all Sundry Debtors ledgers recursively
    debtors_sql = """
    WITH RECURSIVE group_tree AS (
        SELECT name FROM groups 
        WHERE company_id = :company_id AND name = 'Sundry Debtors'
        AND is_deleted = FALSE
        
        UNION ALL
        
        SELECT g.name FROM groups g
        JOIN group_tree gt ON g.parent_name = gt.name
        WHERE g.company_id = :company_id
          AND g.is_deleted = FALSE
    )
    SELECT name FROM ledgers 
    WHERE company_id = :company_id AND group_name IN (SELECT name FROM group_tree) AND is_deleted = FALSE;
    """
    debtor_rows = db.execute(text(debtors_sql), {"company_id": company_id}).fetchall()
    debtors = [r[0] for r in debtor_rows]

    if not debtors:
        return []

    # 2. Query credit sales in Sales / Road Tap Sales vouchers for each debtor inside this period
    sales_sql = """
    SELECT 
        le.ledger_name,
        SUM(le.amount) AS sales_amount
    FROM ledger_entries le
    JOIN vouchers v ON le.voucher_id = v.voucher_id
    WHERE le.company_id = :company_id
      AND le.ledger_name = ANY(:debtors)
      AND le.is_debit = TRUE
      AND v.date >= :from_date
      AND v.date <= :to_date
    GROUP BY le.ledger_name;
    """
    sales_rows = db.execute(text(sales_sql), {
        "company_id": company_id,
        "debtors": debtors,
        "from_date": from_date,
        "to_date": to_date
    }).fetchall()
    sales_dict = {r[0]: float(r[1]) for r in sales_rows}

    days_in_period = (to_date - from_date).days + 1

    # 3. Batch query closing balances for all debtors in 1 single query
    debtor_balances = analytics_service.get_batch_ledger_balances(db, company_id, debtors, to_date)

    results = []

    # 4. For each debtor, calculate receivable turnover days
    for d_name in debtors:
        closing_balance = debtor_balances.get(d_name, 0.0)
        sales = sales_dict.get(d_name, 0.0)
        
        # Only add to list if there is some activity
        if sales != 0.0 or closing_balance != 0.0:
            if sales != 0.0:
                t_days = (abs(closing_balance) / sales) * days_in_period
                receivable_days = max(t_days, 0.0)
            else:
                receivable_days = None
                
            results.append(
                DebtorPaymentPerformanceEntry(
                    name=d_name,
                    closing_balance=closing_balance,
                    credit_sales=sales,
                    receivable_days=receivable_days
                )
            )

    results.sort(key=lambda x: x.name)
    return results


@router.get("/balance-sheet", response_model=BalanceSheetResponse)
@cache_response()
def get_balance_sheet(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns the side-by-side Balance Sheet (Liabilities vs. Assets) for a company.
    """
    validate_company(db, company_id, current_user)

    # 1. Fetch child breakdowns for Liabilities groups in 1 batch SQL query
    liab_groups = ["Capital Account", "Loans (Liability)", "Current Liabilities", "Suspense A/c"]
    liab_batch = analytics_service.get_multi_group_breakdown_batch(db, company_id, liab_groups, to_date, from_date)
    raw_liab_sections = []

    for gname in liab_groups:
        children = liab_batch.get(gname, [])
        
        entries = []
        group_total = 0.0
        for child in children:
            # Liabilities are credit-normal, so negate them for display
            disp_bal = -child.closing_balance
            group_total += disp_bal
            entries.append(
                BalanceSheetSectionEntry(
                    name=child.ledger_name,
                    is_group=child.is_group,
                    closing_balance=disp_bal
                )
            )
        raw_liab_sections.append((gname, group_total, entries))

    # 2. Dynamic Profit & Loss A/c calculation
    pl_opening = 0.0
    trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
    pl_current = trading["net_profit"]
    
    sql_transferred = """
    SELECT COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END), 0)
    FROM ledger_entries le
    JOIN vouchers v ON le.voucher_id = v.voucher_id
    WHERE le.company_id = :company_id 
      AND le.ledger_name = 'Profit & Loss A/c'
      AND v.date >= :from_date AND v.date <= :to_date;
    """
    pl_transferred = float(db.execute(text(sql_transferred), {
        "company_id": company_id,
        "from_date": from_date,
        "to_date": to_date
    }).scalar() or 0.0)
    
    pl_closing = pl_opening + pl_current - pl_transferred
    
    pl_details = BalanceSheetPLDetails(
        opening_balance=pl_opening,
        current_period=pl_current,
        less_transferred=pl_transferred,
        closing_balance=pl_closing
    )

    # 3. Fetch child breakdowns for Assets groups in 1 batch SQL query
    assets_groups = ["Fixed Assets", "Investments", "Current Assets", "Branch / Divisions", "Misc. Expenses (Asset)"]
    assets_batch = analytics_service.get_multi_group_breakdown_batch(db, company_id, assets_groups, to_date, from_date)
    raw_asset_sections = []

    for gname in assets_groups:
        children = assets_batch.get(gname, [])
        
        entries = []
        group_total = 0.0
        for child in children:
            if gname == "Current Assets" and child.ledger_name == "Stock-in-Hand":
                # For Balance Sheet, evaluation must be at to_date!
                stock_ledgers = analytics_service.get_group_ledgers(db, company_id, ["Stock-in-Hand"])
                company = db.query(Company).filter(Company.company_id == company_id).first()
                is_integrated = company.is_integrated if company and company.is_integrated is not None else True
                if is_integrated:
                    disp_bal = analytics_service.get_stock_items_balance(db, company_id, to_date)
                else:
                    disp_bal = analytics_service.get_ledger_balance(db, company_id, stock_ledgers, to_date)
            else:
                disp_bal = child.closing_balance
                
            group_total += disp_bal
            entries.append(
                BalanceSheetSectionEntry(
                    name=child.ledger_name,
                    is_group=child.is_group,
                    closing_balance=disp_bal
                )
            )
        raw_asset_sections.append((gname, group_total, entries))

    # Tally presentation rules: side-shift negative groups and P&L loss
    liabilities_sections = []
    assets_sections = []
    total_liabilities = 0.0
    total_assets = 0.0

    for gname, group_total, entries in raw_liab_sections:
        if group_total < 0:
            pos_val = abs(group_total)
            total_assets += pos_val
            assets_sections.append(
                BalanceSheetGroupEntry(
                    name=gname,
                    total_value=pos_val,
                    entries=[
                        BalanceSheetSectionEntry(
                            name=e.name,
                            is_group=e.is_group,
                            closing_balance=abs(e.closing_balance)
                        ) for e in entries
                    ]
                )
            )
        else:
            total_liabilities += group_total
            liabilities_sections.append(
                BalanceSheetGroupEntry(
                    name=gname,
                    total_value=group_total,
                    entries=entries
                )
            )

    for gname, group_total, entries in raw_asset_sections:
        if group_total < 0:
            pos_val = abs(group_total)
            total_liabilities += pos_val
            liabilities_sections.append(
                BalanceSheetGroupEntry(
                    name=gname,
                    total_value=pos_val,
                    entries=[
                        BalanceSheetSectionEntry(
                            name=e.name,
                            is_group=e.is_group,
                            closing_balance=abs(e.closing_balance)
                        ) for e in entries
                    ]
                )
            )
        else:
            total_assets += group_total
            assets_sections.append(
                BalanceSheetGroupEntry(
                    name=gname,
                    total_value=group_total,
                    entries=entries
                )
            )

    if pl_closing < 0:
        total_assets += abs(pl_closing)
    else:
        total_liabilities += pl_closing

    return BalanceSheetResponse(
        liabilities=liabilities_sections,
        assets=assets_sections,
        pl_details=pl_details,
        total_liabilities=total_liabilities,
        total_assets=total_assets
    )


@router.get("/profit-loss-breakdown", response_model=ProfitLossBreakdownResponse)
@cache_response()
def get_profit_loss_breakdown(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns the Profit & Loss statement breakdown including ledger-level entries.
    """
    validate_company(db, company_id, current_user)

    # 1. Fetch core P&L numbers via analytics service
    trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
    
    # 2. Opening Stock breakdown (Stock-in-Hand at day before from_date)
    day_before = from_date - datetime.timedelta(days=1)
    stock_ledgers = analytics_service.get_group_ledgers(db, company_id, ["Stock-in-Hand"])
    
    opening_entries = []
    for ledger in stock_ledgers:
        bal = abs(analytics_service.get_ledger_balance(db, company_id, [ledger], day_before))
        if bal != 0.0:
            opening_entries.append(
                ProfitLossSectionEntry(
                    name=ledger,
                    is_group=False,
                    closing_balance=bal
                )
            )
            
    # 3. Closing Stock breakdown (Stock-in-Hand at to_date)
    closing_entries = []
    for ledger in stock_ledgers:
        bal = abs(analytics_service.get_ledger_balance(db, company_id, [ledger], to_date))
        if bal != 0.0:
            closing_entries.append(
                ProfitLossSectionEntry(
                    name=ledger,
                    is_group=False,
                    closing_balance=bal
                )
            )

    # 4. Helper to resolve other categories
    def get_section(gname: str, negate: bool = False) -> ProfitLossGroupEntry:
        children = get_group_breakdown(company_id=company_id, group_name=gname, from_date=from_date, to_date=to_date, db=db, current_user=current_user)
        entries = []
        group_total = 0.0
        for child in children:
            val = -child.closing_balance if negate else child.closing_balance
            group_total += val
            entries.append(
                ProfitLossSectionEntry(
                    name=child.ledger_name,
                    is_group=child.is_group,
                    closing_balance=val
                )
            )
        return ProfitLossGroupEntry(
            name=gname,
            total_value=group_total,
            entries=entries
        )

    pl_sections = ["Purchase Accounts", "Direct Expenses", "Sales Accounts", "Direct Incomes", "Indirect Expenses", "Indirect Incomes"]
    pl_batch = analytics_service.get_multi_group_breakdown_batch(db, company_id, pl_sections, to_date, from_date)

    def get_section_from_batch(gname: str, negate: bool = False) -> ProfitLossGroupEntry:
        children = pl_batch.get(gname, [])
        entries = []
        group_total = 0.0
        for child in children:
            val = -child.closing_balance if negate else child.closing_balance
            group_total += val
            entries.append(
                ProfitLossSectionEntry(
                    name=child.ledger_name,
                    is_group=child.is_group,
                    closing_balance=val
                )
            )
        return ProfitLossGroupEntry(
            name=gname,
            total_value=group_total,
            entries=entries
        )

    purchase_accounts = get_section_from_batch("Purchase Accounts")
    direct_expenses = get_section_from_batch("Direct Expenses")
    sales_accounts = get_section_from_batch("Sales Accounts", negate=True)
    direct_incomes = get_section_from_batch("Direct Incomes", negate=True)
    indirect_expenses = get_section_from_batch("Indirect Expenses")
    indirect_incomes = get_section_from_batch("Indirect Incomes", negate=True)


    return ProfitLossBreakdownResponse(
        opening_stock=ProfitLossGroupEntry(name="Opening Stock", total_value=trading["opening_stock"], entries=opening_entries),
        closing_stock=ProfitLossGroupEntry(name="Closing Stock", total_value=trading["closing_stock"], entries=closing_entries),
        purchase_accounts=purchase_accounts,
        sales_accounts=sales_accounts,
        direct_expenses=direct_expenses,
        direct_incomes=direct_incomes,
        indirect_expenses=indirect_expenses,
        indirect_incomes=indirect_incomes,
        gross_profit=trading["gross_profit"],
        net_profit=trading["net_profit"]
    )


@router.get("/prewarm")
@cache_response()
def prewarm_modal_drilldowns(

    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Single-pass background pre-warm endpoint for all modal drilldowns.
    Calculates Balance Sheet, P&L, and Cash Flow breakdown in ~1.5s.
    """
    validate_company(db, company_id, current_user)

    bs = get_balance_sheet(company_id=company_id, from_date=from_date, to_date=to_date, db=db, current_user=current_user)
    pl = get_profit_loss_breakdown(company_id=company_id, from_date=from_date, to_date=to_date, db=db, current_user=current_user)

    try:
        cf_bd = get_cash_flow_breakdown(company_id=company_id, group_name=None, from_date=from_date, to_date=to_date, db=db, current_user=current_user)
    except Exception:
        cf_bd = []

    groups = ['Current Assets', 'Current Liabilities', 'Sundry Debtors', 'Sundry Creditors', 'Cash-in-Hand', 'Bank Accounts']
    try:
        group_data = analytics_service.get_multi_group_breakdown_batch(db, company_id, groups, to_date, from_date)
    except Exception:
        group_data = {}

    return {
        "balance_sheet": bs,
        "profit_loss": pl,
        "group_breakdowns": group_data,
        "cash_flow_breakdown": cf_bd,
    }









