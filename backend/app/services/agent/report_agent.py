"""
Report Agent — generates comprehensive AI financial reports using existing report_service with deterministic date resolution.
"""
import datetime
import re
from app.services.agent.state import AgentState
from app.services.agent.date_resolver import resolve_period
from app.services.report_service import report_service, VALID_REPORT_TYPES


REPORT_TYPE_KEYWORDS = {
    "monthly_health": ["monthly health", "health report", "financial health", "monthly report", "overall health", "health"],
    "expense_analysis": ["expense", "cost", "spending", "expenditure", "overhead"],
    "revenue_analysis": ["revenue", "sales", "income", "top line", "growth"],
    "working_capital": ["working capital", "liquidity", "cash position", "receivables cycle"],
    "board_summary": ["board", "executive", "executive summary", "board-ready", "investor", "deck summary"],
}


def report_agent(state: AgentState) -> dict:
    from app.core.db import SessionLocal
    
    prompt_lower = state["prompt"].lower()
    report_type = "monthly_health"
    
    for rtype, keywords in REPORT_TYPE_KEYWORDS.items():
        if any(kw in prompt_lower for kw in keywords):
            report_type = rtype
            break
    
    company_id = state.get("company_id")
    if not company_id:
        return {
            "ai_response": "To generate automated financial health reports or performance summaries, please select a company from the top dropdown menu. You are currently in **General Mode**.",
            "metadata": {"general_mode_prompt": True}
        }

    db = SessionLocal()
    try:
        from_date, to_date = _resolve_report_dates(state["prompt"], db, company_id)

        result = report_service.generate_report(
            db=db,
            company_id=company_id,
            report_type=report_type,
            from_date=from_date,
            to_date=to_date,
            user_id=state.get("user_id"),
        )
        
        report_id = result.get("report_id")
        narrative = result.get("narrative", "Report generated successfully.")
        report_title = result.get("report_title", "Financial Report")
        
        response_text = (
            f"## {report_title} Generated ✅\n\n"
            f"**Period:** {result.get('from_date')} to {result.get('to_date')}\n"
            f"**Company:** {result.get('company_name')}\n\n"
            f"{narrative}\n\n"
            f"📥 **Download:** [Download Official PDF Report](/api/v1/reports/{report_id}/pdf)"
        )
        
        return {
            **state,
            "ai_response": response_text,
            "metadata": {
                "report_id": report_id,
                "report_type": report_type,
                "download_url": f"/api/v1/reports/{report_id}/pdf",
            }
        }
    except Exception as e:
        return {
            **state,
            "ai_response": f"❌ Failed to generate report: {str(e)}"
        }
    finally:
        db.close()


def _resolve_report_dates(prompt: str, db=None, company_id=None) -> tuple[datetime.date, datetime.date]:
    from app.services.agent.date_resolver import extract_and_resolve_period
    import calendar

    # 1. Try date resolver for full prompt phrases (e.g., "last month", "July", "Q1", "FY 25-26")
    resolved = extract_and_resolve_period(prompt)
    if resolved:
        return resolved

    today = datetime.date.today()
    prompt_lower = prompt.lower()
    
    period_phrases = [
        "last month", "this month", "last quarter", "this quarter",
        "q1", "q2", "q3", "q4", "this fy", "last fy", "ytd",
    ]
    for phrase in period_phrases:
        if phrase in prompt_lower:
            res = resolve_period(phrase, today)
            if res:
                return res
    
    for month_num in range(1, 13):
        month_name = calendar.month_name[month_num].lower()
        month_abbr = calendar.month_abbr[month_num].lower()
        if month_name in prompt_lower or month_abbr in prompt_lower:
            year_match = re.search(r'(\d{4})', prompt)
            year = int(year_match.group(1)) if year_match else today.year
            res = resolve_period(f"{month_name} {year}", today)
            if res:
                return res
    
    # 2. Check company's latest voucher date if no date was specified in the prompt
    if db and company_id:
        try:
            from app.models.voucher import Voucher
            latest_v = db.query(Voucher).filter(Voucher.company_id == company_id).order_by(Voucher.date.desc()).first()
            if latest_v and latest_v.date:
                ref_date = latest_v.date
                prev_m = ref_date.month - 1 if ref_date.month > 1 else 12
                prev_y = ref_date.year if ref_date.month > 1 else ref_date.year - 1
                last_day = calendar.monthrange(prev_y, prev_m)[1]
                return (datetime.date(prev_y, prev_m, 1), datetime.date(prev_y, prev_m, last_day))
        except Exception:
            pass

    # 3. Default fallback: Last complete calendar month
    first_of_current = today.replace(day=1)
    last_of_prev = first_of_current - datetime.timedelta(days=1)
    first_of_prev = last_of_prev.replace(day=1)
    return (first_of_prev, last_of_prev)
