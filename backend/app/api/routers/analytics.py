from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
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

class TradingDetailsResponse(BaseModel):
    sales_accounts: float = Field(..., description="Net sales revenue amount")
    purchase_accounts: float = Field(..., description="Net purchase cost amount")
    direct_expenses: float = Field(..., description="Total direct expenses")
    direct_incomes: float = Field(..., description="Total direct incomes")
    indirect_expenses: float = Field(..., description="Total indirect expenses")
    indirect_incomes: float = Field(..., description="Total indirect incomes")
    opening_stock: float = Field(..., description="Opening inventory value")
    closing_stock: float = Field(..., description="Closing inventory value")
    gross_profit: float = Field(..., description="Calculated Gross Profit")
    net_profit: float = Field(..., description="Calculated Net Profit")

class CashFlowResponse(BaseModel):
    inflow: float = Field(..., description="Total cash inflow (debits excluding contras)")
    outflow: float = Field(..., description="Total cash outflow (credits excluding contras)")
    net_flow: float = Field(..., description="Net cash flow movement")

class AssetsLiabilitiesResponse(BaseModel):
    current_assets: float = Field(..., description="Total Current Assets (excluding stock-in-hand)")
    current_liabilities: float = Field(..., description="Total Current Liabilities")
    cash_in_hand: float = Field(..., description="Net cash in hand balance")
    bank_accounts: float = Field(..., description="Net bank accounts balance")
    sundry_debtors: float = Field(default=0.0, description="Total Sundry Debtors balance")
    sundry_creditors: float = Field(default=0.0, description="Total Sundry Creditors balance")

class TrendEntry(BaseModel):
    month: str = Field(..., description="Trend month in YYYY-MM format")
    sales: float = Field(..., description="Monthly sales amount")
    purchase: float = Field(..., description="Monthly purchase amount")

class RatioResponse(BaseModel):
    current_ratio: float = Field(..., description="Current Assets / Current Liabilities")
    quick_ratio: float | None = Field(default=None, description="Current Assets - Stock-in-Hand / Current Liabilities")
    debt_equity_ratio: str = Field(..., description="Total Debt : Equity ratio string representation")
    inventory_turnover: float = Field(..., description="COGS / Average Stock")
    receivable_days: float = Field(..., description="Receivable turnover in days")

# --- Helper function to validate company existence and scoping ---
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

@router.get("/trading-details", response_model=TradingDetailsResponse)
@cache_response()
def get_trading_details(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Fetches Sales, Purchases, Gross Profit, Net Profit, and Stock Valuations.
    """
    validate_company(db, company_id, current_user)
    try:
        return analytics_service.get_trading_details(db, company_id, from_date, to_date)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate trading details: {str(e)}"
        )

@router.get("/cash-flow", response_model=CashFlowResponse)
@cache_response()
def get_cash_flow(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Calculates Cash Inflows, Cash Outflows, and Net Cash Flow (excluding internal Contra transfers).
    """
    validate_company(db, company_id, current_user)
    try:
        return analytics_service.get_cash_flow(db, company_id, from_date, to_date)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate cash flow: {str(e)}"
        )

@router.get("/assets-liabilities", response_model=AssetsLiabilitiesResponse)
@cache_response()
def get_assets_liabilities(
    company_id: str,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    from_date: datetime.date | None = None
):
    """
    Fetches snapshot balances of Current Assets, Liabilities, Cash, and Bank balances.
    """
    validate_company(db, company_id, current_user)
    try:
        return analytics_service.get_assets_liabilities(db, company_id, to_date, from_date)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate assets/liabilities: {str(e)}"
        )

@router.get("/sales-purchase-trends", response_model=List[TrendEntry])
@cache_response()
def get_sales_purchase_trends(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Returns monthly trend values of Sales and Purchases for visualization.
    """
    validate_company(db, company_id, current_user)
    try:
        return analytics_service.get_sales_purchase_trends(db, company_id, from_date, to_date)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate trends: {str(e)}"
        )

@router.get("/ratios", response_model=RatioResponse)
@cache_response()
def get_ratios(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Calculates key financial ratios including Current Ratio, Debt/Equity, and Turnover rates.
    """
    validate_company(db, company_id, current_user)
    try:
        return analytics_service.get_accounting_ratios(db, company_id, from_date, to_date)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate ratios: {str(e)}"
        )

@router.get("/workspace-warmup")
@cache_response()
def get_workspace_warmup(

    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Single-pass workspace warmup endpoint that computes & caches core dashboard cards
    AND top modal drilldowns in a single fast server pass (~1.2s total execution).
    """
    validate_company(db, company_id, current_user)
    from_str = from_date.strftime("%Y-%m-%d")
    to_str = to_date.strftime("%Y-%m-%d")

    trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
    cash_flow = analytics_service.get_cash_flow(db, company_id, from_date, to_date)
    assets_liab = analytics_service.get_assets_liabilities(db, company_id, to_date, from_date)
    trends = analytics_service.get_sales_purchase_trends(db, company_id, from_date, to_date)
    ratios = analytics_service.get_accounting_ratios(db, company_id, from_date, to_date, trading=trading, assets_liab=assets_liab)


    return {
        "trading": trading,
        "cash_flow": cash_flow,
        "assets_liabilities": assets_liab,
        "trends": trends,
        "ratios": ratios,
    }


@router.post("/clear-cache")
def clear_company_cache(company_id: str):
    """
    Purges in-memory RAM cache entries for a specific company ID
    and immediately triggers background pre-computation of workspace and modal drilldowns.
    """
    from app.core.cache import cfo_cache
    from app.services.analytics_precompute import trigger_background_precompute
    purged = cfo_cache.invalidate_company(company_id)
    trigger_background_precompute(company_id)
    return {"status": "success", "company_id": company_id, "purged_entries": purged, "precompute_triggered": True}


@router.get("/sync-version")
def get_sync_version(company_id: str, db: Annotated[Session, Depends(get_db)]):
    """
    Returns the last sync timestamp for a specific company ID.
    Used by frontend client cache for fast invalidation checks.
    """
    comp = db.query(Company).filter(Company.company_id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Company not found")
    
    last_sync = comp.last_sync_time.isoformat() if comp.last_sync_time else None
    return {"company_id": company_id, "last_sync_time": last_sync}




