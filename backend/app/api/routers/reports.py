import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.company import Company
from app.models.user_company import UserCompanyAssociation
from app.services.report_service import report_service, VALID_REPORT_TYPES
from app.services.report_pdf_service import generate_report_pdf

router = APIRouter()


class GenerateReportRequest(BaseModel):
    company_id: str = Field(..., description="Target company ID")
    report_type: str = Field(..., description="Report type identifier")
    from_date: datetime.date = Field(..., description="Start date (YYYY-MM-DD)")
    to_date: datetime.date = Field(..., description="End date (YYYY-MM-DD)")
    force_regenerate: bool = Field(False, description="Set True to bypass cache")


def validate_company_access(db: Session, company_id: str, current_user: User):
    company = db.query(Company).filter(Company.company_id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID '{company_id}' not found.",
        )

    if current_user.is_super_admin:
        return company

    assoc = (
        db.query(UserCompanyAssociation)
        .filter(
            UserCompanyAssociation.user_id == current_user.user_id,
            UserCompanyAssociation.company_id == company_id,
        )
        .first()
    )
    if not assoc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this company.",
        )
    return company


@router.post("/generate", response_model=dict)
def generate_report(
    req: GenerateReportRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Generates a financial report using AI narrative (or pure data for Trial Balance).
    Returns cached report if available and fresh.
    """
    validate_company_access(db, req.company_id, current_user)

    if req.from_date > req.to_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="from_date cannot be after to_date",
        )

    if req.report_type not in VALID_REPORT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid report_type: '{req.report_type}'. Allowed types: {list(VALID_REPORT_TYPES.keys())}",
        )

    try:
        result = report_service.generate_report(
            db=db,
            company_id=req.company_id,
            report_type=req.report_type,
            from_date=req.from_date,
            to_date=req.to_date,
            user_id=current_user.user_id,
            force_regenerate=req.force_regenerate,
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}",
        )


@router.get("/list", response_model=dict)
def list_reports(
    company_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Lists all previously generated reports for a company.
    """
    validate_company_access(db, company_id, current_user)
    reports = report_service.list_reports(db, company_id)
    return {"reports": reports}


@router.get("/{report_id}", response_model=dict)
def get_report_by_id(
    report_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Fetches a single report by report_id.
    """
    report = report_service.get_report(db, report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found.",
        )

    # Validate access
    validate_company_access(db, report["company_id"], current_user)

    return report


@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Downloads report as a PDF file.
    """
    report = report_service.get_report(db, report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found.",
        )

    validate_company_access(db, report["company_id"], current_user)

    try:
        pdf_bytes = generate_report_pdf(report)

        # Build clean custom filename e.g. Monthly_Financial_Health_PUNAR_ENTERPRISE_June_2026.pdf
        import calendar
        import re

        title = report.get("report_title", "Report")
        company_name = report.get("company_name", "Company")
        from_str = report.get("from_date", "")
        to_str = report.get("to_date", "")

        clean_title = re.sub(r'[^a-zA-Z0-9]+', '_', title).strip('_')
        clean_company = re.sub(r'[^a-zA-Z0-9]+', '_', company_name).strip('_')

        try:
            from_d = datetime.datetime.strptime(from_str, "%Y-%m-%d").date()
            to_d = datetime.datetime.strptime(to_str, "%Y-%m-%d").date()
            last_day = calendar.monthrange(from_d.year, from_d.month)[1]

            if from_d.day == 1 and from_d.year == to_d.year and from_d.month == to_d.month and to_d.day == last_day:
                month_name = from_d.strftime("%B")
                period_str = f"{month_name}_{from_d.year}"
            else:
                period_str = f"{from_str}_to_{to_str}"
        except Exception:
            period_str = f"{from_str}_to_{to_str}"

        filename = f"{clean_title}_{clean_company}_{period_str}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF: {str(e)}",
        )


@router.delete("/{report_id}", response_model=dict)
def delete_report(
    report_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    """
    Deletes a report permanently from the database.
    """
    import uuid
    from app.models.generated_report import GeneratedReport

    try:
        report_uuid = uuid.UUID(report_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid report_id format")

    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_uuid).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Report '{report_id}' not found")

    validate_company_access(db, str(report.company_id), current_user)

    db.delete(report)
    db.commit()

    return {"status": "success", "message": f"Report '{report_id}' deleted successfully"}

