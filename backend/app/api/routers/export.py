"""
Export API Router for PDF report generation.

Endpoints:
  GET  /export/pdf          — Single-period PDF download
  GET  /export/pdf-compare  — Comparison PDF download (Period A vs B)
  POST /export/pdf-multi    — Multi-period ZIP download (multiple PDFs)
"""
import io
import zipfile
import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Annotated

from app.core.db import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.company import Company
from app.models.user_company import UserCompanyAssociation
from app.services.analytics_service import analytics_service
from app.services.pdf_service import PDFReportGenerator, CompareReportGenerator

router = APIRouter()


# ─── Access Control (same as analytics.py) ────────────────────────────────────

def validate_company(db: Session, company_id: str, current_user: User):
    """Validate company exists and user has access. 404-cloaks unauthorized."""
    company = db.query(Company).filter(Company.company_id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found."
        )
    if current_user.role != "admin":
        is_assoc = db.query(UserCompanyAssociation).filter(
            UserCompanyAssociation.user_id == current_user.user_id,
            UserCompanyAssociation.company_id == company_id
        ).first()
        if not is_assoc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company not found."
            )
    return company


# ─── Data Gathering (uses same cached code paths) ────────────────────────────

def _gather_report_data(db: Session, company_id: str, from_date: datetime.date,
                        to_date: datetime.date, current_user: User) -> dict:
    """
    Gather all data needed for a single-period PDF report.
    Uses the same analytics_service methods that the workspace-warmup endpoint uses,
    so if the user just loaded the dashboard, the data is already cached at the
    @cache_response() level on those endpoints.
    """
    # Import the endpoint functions that have @cache_response() applied
    from app.api.routers.analytics import get_workspace_warmup
    from app.api.routers.drill_down import (
        get_profit_loss_breakdown,
        get_balance_sheet,
        get_cash_flow_breakdown,
        get_receivables_payment_performance,
        get_cash_flow_monthly,
    )

    # 1. Core dashboard data (trading, cash flow, assets/liabilities, trends, ratios)
    # This calls the @cache_response()-decorated workspace_warmup which caches all core data
    warmup = get_workspace_warmup(
        company_id=company_id,
        from_date=from_date,
        to_date=to_date,
        db=db,
        current_user=current_user,
    )

    # 2. P&L breakdown (cached via @cache_response())
    profit_loss = get_profit_loss_breakdown(
        company_id=company_id,
        from_date=from_date,
        to_date=to_date,
        db=db,
        current_user=current_user,
    )

    # 3. Balance Sheet (cached via @cache_response())
    balance_sheet = get_balance_sheet(
        company_id=company_id,
        from_date=from_date,
        to_date=to_date,
        db=db,
        current_user=current_user,
    )

    # 4. Cash Flow breakdown (top-level groups)
    try:
        cf_breakdown = get_cash_flow_breakdown(
            company_id=company_id,
            group_name=None,
            from_date=from_date,
            to_date=to_date,
            db=db,
            current_user=current_user,
        )
    except Exception:
        cf_breakdown = []

    # 5. Cash Flow monthly
    try:
        cf_monthly = get_cash_flow_monthly(
            company_id=company_id,
            from_date=from_date,
            to_date=to_date,
            db=db,
            current_user=current_user,
        )
    except Exception:
        cf_monthly = []

    # Serialize Pydantic models / dict-like objects to plain dicts
    def _to_dict(obj):
        if obj is None:
            return {}
        if isinstance(obj, dict):
            return {k: _to_dict(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_to_dict(item) for item in obj]
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        if hasattr(obj, "__dict__"):
            return {k: _to_dict(v) for k, v in obj.__dict__.items() if not k.startswith("_")}
        return obj

    warmup_dict = _to_dict(warmup)

    return {
        "trading": warmup_dict.get("trading", {}),
        "cash_flow": warmup_dict.get("cash_flow", {}),
        "assets_liabilities": warmup_dict.get("assets_liabilities", {}),
        "trends": warmup_dict.get("trends", []),
        "ratios": warmup_dict.get("ratios", {}),
        "profit_loss": _to_dict(profit_loss),
        "balance_sheet": _to_dict(balance_sheet),
        "cash_flow_breakdown": _to_dict(cf_breakdown),
        "cash_flow_monthly": _to_dict(cf_monthly),
    }


def _make_filename(company_name: str, from_date, to_date, suffix: str = "") -> str:
    """Generate a clean filename for the PDF."""
    clean_name = "".join(c if c.isalnum() or c in " _-" else "" for c in company_name).strip()
    clean_name = clean_name.replace(" ", "_")

    if isinstance(from_date, str):
        from_date = datetime.datetime.strptime(from_date, "%Y-%m-%d").date()
    if isinstance(to_date, str):
        to_date = datetime.datetime.strptime(to_date, "%Y-%m-%d").date()

    fy = f"FY{from_date.year}-{str(to_date.year)[-2:]}"
    if suffix:
        return f"{clean_name}_{fy}_{suffix}.pdf"
    return f"{clean_name}_{fy}.pdf"


# ─── Single Period PDF ────────────────────────────────────────────────────────

@router.get("/pdf")
def export_pdf(
    company_id: str,
    from_date: datetime.date,
    to_date: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Generate and download a single-period financial report PDF."""
    company = validate_company(db, company_id, current_user)

    data = _gather_report_data(db, company_id, from_date, to_date, current_user)

    generator = PDFReportGenerator(
        company_name=company.name,
        from_date=from_date.isoformat(),
        to_date=to_date.isoformat(),
        company_start_date=company.start_date.isoformat() if company.start_date else None,
    )
    pdf_bytes = generator.generate(data)

    filename = _make_filename(company.name, from_date, to_date)

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )


# ─── Compare Mode PDF ────────────────────────────────────────────────────────

@router.get("/pdf-compare")
def export_pdf_compare(
    company_id: str,
    from_date_a: datetime.date,
    to_date_a: datetime.date,
    from_date_b: datetime.date,
    to_date_b: datetime.date,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Generate and download a comparison PDF (Period A vs Period B)."""
    company = validate_company(db, company_id, current_user)

    data_a = _gather_report_data(db, company_id, from_date_a, to_date_a, current_user)
    data_b = _gather_report_data(db, company_id, from_date_b, to_date_b, current_user)

    generator = CompareReportGenerator(
        company_name=company.name,
        from_date_a=from_date_a.isoformat(),
        to_date_a=to_date_a.isoformat(),
        from_date_b=from_date_b.isoformat(),
        to_date_b=to_date_b.isoformat(),
        company_start_date=company.start_date.isoformat() if company.start_date else None,
    )
    pdf_bytes = generator.generate(data_a, data_b)

    filename = _make_filename(
        company.name, from_date_a, to_date_a,
        suffix=f"vs_FY{from_date_b.year}-{str(to_date_b.year)[-2:]}"
    )

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(pdf_bytes)),
        },
    )


# ─── Multi-Period ZIP ─────────────────────────────────────────────────────────

class PeriodRange(BaseModel):
    from_date: datetime.date
    to_date: datetime.date

class MultiExportRequest(BaseModel):
    company_id: str
    periods: List[PeriodRange]

@router.post("/pdf-multi")
def export_pdf_multi(
    request: MultiExportRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Generate multiple period PDFs and return as a single ZIP file."""
    company = validate_company(db, request.company_id, current_user)

    if not request.periods:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one period is required."
        )

    # If only one period, return PDF directly (no ZIP needed)
    if len(request.periods) == 1:
        p = request.periods[0]
        data = _gather_report_data(db, request.company_id, p.from_date, p.to_date, current_user)
        generator = PDFReportGenerator(
            company_name=company.name,
            from_date=p.from_date.isoformat(),
            to_date=p.to_date.isoformat(),
            company_start_date=company.start_date.isoformat() if company.start_date else None,
        )
        pdf_bytes = generator.generate(data)
        filename = _make_filename(company.name, p.from_date, p.to_date)
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(pdf_bytes)),
            },
        )

    # Multiple periods → ZIP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for period in request.periods:
            data = _gather_report_data(
                db, request.company_id, period.from_date, period.to_date, current_user
            )
            generator = PDFReportGenerator(
                company_name=company.name,
                from_date=period.from_date.isoformat(),
                to_date=period.to_date.isoformat(),
                company_start_date=company.start_date.isoformat() if company.start_date else None,
            )
            pdf_bytes = generator.generate(data)
            filename = _make_filename(company.name, period.from_date, period.to_date)
            zf.writestr(filename, pdf_bytes)

    zip_buffer.seek(0)
    clean_name = "".join(c if c.isalnum() or c in " _-" else "" for c in company.name).strip().replace(" ", "_")
    zip_filename = f"{clean_name}_Financial_Reports.zip"

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{zip_filename}"',
        },
    )
