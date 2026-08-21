import datetime
from datetime import timedelta
import json
import uuid
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.models.generated_report import GeneratedReport
from app.models.company import Company
from app.services.analytics_service import analytics_service
from app.services.llm_client import call_llm
from app.services.report_prompts import get_prompt, PROMPT_VERSION

VALID_REPORT_TYPES = {
    "monthly_health": "Monthly Financial Health",
    "expense_analysis": "Expense Analysis & Cost Control",
    "revenue_analysis": "Revenue Analysis & Trends",
    "working_capital": "Working Capital Analysis",
    "board_summary": "Board-Ready Executive Summary",
    "trial_balance": "Trial Balance",
}


class ReportService:
    def _compute_previous_period(self, from_date: datetime.date, to_date: datetime.date) -> tuple[datetime.date, datetime.date]:
        """
        Calculates the previous equivalent period for comparison.
        Exact calendar month, exact FY, or fallback to same duration.
        """
        import calendar

        # 1. Full single calendar month (e.g. June 1 to June 30 -> May 1 to May 31)
        last_day_of_month = calendar.monthrange(from_date.year, from_date.month)[1]
        if (
            from_date.day == 1
            and to_date.day == last_day_of_month
            and from_date.month == to_date.month
            and from_date.year == to_date.year
        ):
            if from_date.month == 1:
                prev_year = from_date.year - 1
                prev_month = 12
            else:
                prev_year = from_date.year
                prev_month = from_date.month - 1

            prev_last_day = calendar.monthrange(prev_year, prev_month)[1]
            prev_from = datetime.date(prev_year, prev_month, 1)
            prev_to = datetime.date(prev_year, prev_month, prev_last_day)
            return prev_from, prev_to

        # 2. Strict Indian Financial Year Quarters (Apr-Jun -> Jan-Mar, Jul-Sep -> Apr-Jun, Oct-Dec -> Jul-Sep, Jan-Mar -> Oct-Dec)
        if from_date.month == 4 and from_date.day == 1 and to_date.month == 6 and to_date.day == 30:
            return datetime.date(from_date.year, 1, 1), datetime.date(from_date.year, 3, 31)
        if from_date.month == 7 and from_date.day == 1 and to_date.month == 9 and to_date.day == 30:
            return datetime.date(from_date.year, 4, 1), datetime.date(from_date.year, 6, 30)
        if from_date.month == 10 and from_date.day == 1 and to_date.month == 12 and to_date.day == 31:
            return datetime.date(from_date.year, 7, 1), datetime.date(from_date.year, 9, 30)
        if from_date.month == 1 and from_date.day == 1 and to_date.month == 3 and to_date.day == 31:
            return datetime.date(from_date.year - 1, 10, 1), datetime.date(from_date.year - 1, 12, 31)

        # 3. Full Indian Financial Year (Apr 1 to Mar 31)
        if (
            from_date.month == 4
            and from_date.day == 1
            and to_date.month == 3
            and to_date.day == 31
            and (to_date.year - from_date.year == 1)
        ):
            prev_from = datetime.date(from_date.year - 1, 4, 1)
            prev_to = datetime.date(to_date.year - 1, 3, 31)
            return prev_from, prev_to

        # 4. Fallback: exact same duration immediately before
        duration = (to_date - from_date).days + 1
        prev_to = from_date - timedelta(days=1)
        prev_from = prev_to - timedelta(days=duration - 1)
        return prev_from, prev_to

    def _format_period_label(self, from_date: datetime.date, to_date: datetime.date) -> str:
        """
        Formats standardized period labels e.g. 'Q4 FY 2025-26 (01 Jan 2026 to 31 Mar 2026)',
        'JUNE 2026 (01 Jun 2026 to 30 Jun 2026)', or '01 Jan 2026 to 31 Mar 2026'.
        """
        import calendar
        sub_lbl = f"{from_date.strftime('%d %b %Y')} to {to_date.strftime('%d %b %Y')}"

        last_day = calendar.monthrange(from_date.year, from_date.month)[1]
        if from_date.day == 1 and to_date.day == last_day and from_date.month == to_date.month and from_date.year == to_date.year:
            return f"{from_date.strftime('%B %Y').upper()} ({sub_lbl})"

        fy_year = from_date.year if from_date.month >= 4 else from_date.year - 1
        fy_str = f"FY {fy_year}-{str(fy_year + 1)[2:]}"

        if from_date.month == 4 and from_date.day == 1 and to_date.month == 6 and to_date.day == 30:
            return f"Q1 {fy_str} ({sub_lbl})"
        if from_date.month == 7 and from_date.day == 1 and to_date.month == 9 and to_date.day == 30:
            return f"Q2 {fy_str} ({sub_lbl})"
        if from_date.month == 10 and from_date.day == 1 and to_date.month == 12 and to_date.day == 31:
            return f"Q3 {fy_str} ({sub_lbl})"
        if from_date.month == 1 and from_date.day == 1 and to_date.month == 3 and to_date.day == 31:
            return f"Q4 {fy_str} ({sub_lbl})"

        if from_date.month == 4 and from_date.day == 1 and to_date.month == 3 and to_date.day == 31 and to_date.year - from_date.year == 1:
            return f"FULL {fy_str} ({sub_lbl})"

        return sub_lbl

    def _gather_data_for_report(self, db: Session, company_id: str, report_type: str, from_date: datetime.date, to_date: datetime.date) -> Dict[str, Any]:
        """
        Gathers specific financial data slice depending on report type.
        """
        if report_type == "monthly_health":
            return {
                "trading": analytics_service.get_trading_details(db, company_id, from_date, to_date),
                "cash_flow": analytics_service.get_cash_flow(db, company_id, from_date, to_date),
                "assets_liabilities": analytics_service.get_assets_liabilities(db, company_id, to_date, from_date),
                "ratios": analytics_service.get_accounting_ratios(db, company_id, from_date, to_date),
                "trends": analytics_service.get_sales_purchase_trends(db, company_id, from_date, to_date),
            }

        elif report_type == "expense_analysis":
            # Direct & Indirect expense ledgers and trends
            indirect_ledgers = analytics_service.get_group_ledgers(db, company_id, ["Indirect Expenses"])
            direct_ledgers = analytics_service.get_group_ledgers(db, company_id, ["Direct Expenses"])

            indirect_balances = analytics_service.get_batch_ledger_balances(db, company_id, indirect_ledgers, to_date, from_date)
            direct_balances = analytics_service.get_batch_ledger_balances(db, company_id, direct_ledgers, to_date, from_date)

            tot_dir = sum(v for v in direct_balances.values() if isinstance(v, (int, float)))
            tot_indir = sum(v for v in indirect_balances.values() if isinstance(v, (int, float)))
            tot_exp = tot_dir + tot_indir

            return {
                "total_expenses": tot_exp,
                "total_direct_expenses": tot_dir,
                "total_indirect_expenses": tot_indir,
                "direct_expenses": direct_balances,
                "indirect_expenses": indirect_balances,
                "trends": analytics_service.get_sales_purchase_trends(db, company_id, from_date, to_date),
            }

        elif report_type == "revenue_analysis":
            sales_ledgers = analytics_service.get_group_ledgers(db, company_id, ["Sales Accounts", "Direct Incomes", "Indirect Incomes"])
            sales_balances = analytics_service.get_batch_ledger_balances(db, company_id, sales_ledgers, to_date, from_date)

            # Sanitize credit balances to positive revenue values
            sanitized_sales = {k: abs(v) if isinstance(v, (int, float)) else v for k, v in sales_balances.items()}

            trading_summary = analytics_service.get_trading_details(db, company_id, from_date, to_date)
            tot_sales = trading_summary.get("sales_accounts", 0.0)
            gross_profit = trading_summary.get("gross_profit", 0.0)
            net_profit = trading_summary.get("net_profit", 0.0)

            return {
                "total_sales_revenue": tot_sales,
                "gross_profit_amount": gross_profit,
                "net_profit_amount": net_profit,
                "sales_and_income": sanitized_sales,
                "trading_summary": trading_summary,
                "cash_flow": analytics_service.get_cash_flow(db, company_id, from_date, to_date),
                "trends": analytics_service.get_sales_purchase_trends(db, company_id, from_date, to_date),
                "quarterly_trends": analytics_service.get_quarterly_trends(db, company_id, to_date),
            }

        elif report_type == "working_capital":
            assets_liab = analytics_service.get_assets_liabilities(db, company_id, to_date, from_date)
            all_ratios = analytics_service.get_accounting_ratios(db, company_id, from_date, to_date)
            stock_items = analytics_service.get_stock_items_balance(db, company_id, to_date)

            # Filter liquidity ratios
            liquidity_ratios = {
                "current_ratio": all_ratios.get("current_ratio"),
                "quick_ratio": all_ratios.get("quick_ratio"),
                "receivable_days": all_ratios.get("receivable_days"),
                "payable_days": all_ratios.get("payable_days"),
                "inventory_turnover": all_ratios.get("inventory_turnover"),
            }

            return {
                "assets_liabilities": assets_liab,
                "liquidity_ratios": liquidity_ratios,
                "closing_stock_value": sum(s.get("amount", 0.0) for s in stock_items) if stock_items else 0.0,
            }

        elif report_type == "board_summary":
            return {
                "trading": analytics_service.get_trading_details(db, company_id, from_date, to_date),
                "cash_flow": analytics_service.get_cash_flow(db, company_id, from_date, to_date),
                "assets_liabilities": analytics_service.get_assets_liabilities(db, company_id, to_date, from_date),
                "ratios": analytics_service.get_accounting_ratios(db, company_id, from_date, to_date),
            }

        elif report_type == "trial_balance":
            return self._gather_trial_balance_data(db, company_id, from_date, to_date)

        return {}

    def _gather_trial_balance_data(self, db: Session, company_id: str, from_date: datetime.date, to_date: datetime.date) -> Dict[str, Any]:
        """
        Pure data: returns all ledgers with opening, debit, credit, closing balances.
        """
        root_groups = [
            "Capital Account", "Loans (Liability)", "Current Liabilities",
            "Current Assets", "Fixed Assets", "Investments", "Suspense A/c",
            "Sales Accounts", "Purchase Accounts", "Direct Expenses",
            "Direct Incomes", "Indirect Expenses", "Indirect Incomes"
        ]

        all_ledgers = analytics_service.get_group_ledgers(db, company_id, root_groups)
        closing_balances = analytics_service.get_batch_ledger_balances(db, company_id, all_ledgers, to_date)

        trial_balance_rows = []
        total_debit = 0.0
        total_credit = 0.0

        for ledger_name in sorted(all_ledgers):
            bal = closing_balances.get(ledger_name, 0.0)
            if abs(bal) > 0.01:
                is_debit = bal >= 0
                debit_amt = bal if is_debit else 0.0
                credit_amt = abs(bal) if not is_debit else 0.0

                total_debit += debit_amt
                total_credit += credit_amt

                trial_balance_rows.append({
                    "ledger_name": ledger_name,
                    "debit": debit_amt,
                    "credit": credit_amt,
                    "closing_balance": bal,
                })

        return {
            "period": f"{from_date} to {to_date}",
            "ledgers": trial_balance_rows,
            "total_debit": round(total_debit, 2),
            "total_credit": round(total_credit, 2),
            "difference": round(abs(total_debit - total_credit), 2),
        }

    def generate_report(
        self,
        db: Session,
        company_id: str,
        report_type: str,
        from_date: datetime.date,
        to_date: datetime.date,
        user_id: Optional[uuid.UUID] = None,
        force_regenerate: bool = False,
    ) -> Dict[str, Any]:
        """
        Generates a new report or returns a cached one if fresh.
        """
        if report_type not in VALID_REPORT_TYPES:
            raise ValueError(f"Invalid report type: '{report_type}'. Must be one of {list(VALID_REPORT_TYPES.keys())}")

        company = db.query(Company).filter(Company.company_id == company_id).first()
        if not company:
            raise ValueError("Company not found")

        company_sync_version = company.last_sync_time

        # 1. Check cache if not forcing regenerate
        if not force_regenerate:
            existing = (
                db.query(GeneratedReport)
                .filter(
                    GeneratedReport.company_id == company_id,
                    GeneratedReport.report_type == report_type,
                    GeneratedReport.from_date == from_date,
                    GeneratedReport.to_date == to_date,
                    GeneratedReport.status == "ready",
                )
                .order_by(GeneratedReport.created_at.desc())
                .first()
            )

            if existing:
                # Check if sync_version matches
                if existing.sync_version == company_sync_version or (company_sync_version is None and existing.sync_version is None):
                    return {
                        "report_id": str(existing.id),
                        "report_type": existing.report_type,
                        "report_title": VALID_REPORT_TYPES.get(existing.report_type, existing.report_type),
                        "from_date": existing.from_date.isoformat(),
                        "to_date": existing.to_date.isoformat(),
                        "narrative": existing.llm_narrative,
                        "report_data": existing.report_data,
                        "status": existing.status,
                        "is_cached": True,
                        "generated_at": existing.created_at.isoformat() if existing.created_at else None,
                        "company_name": company.name,
                        "model_name": existing.model_name,
                        "generation_duration_ms": existing.generation_duration_ms,
                    }
                else:
                    # Mark existing report stale
                    existing.status = "stale"
                    db.commit()

        # 2. Gather data for current period
        current_data = self._gather_data_for_report(db, company_id, report_type, from_date, to_date)

        # 3. Handle Trial Balance (pure data, no LLM)
        if report_type == "trial_balance":
            report_record = GeneratedReport(
                company_id=company_id,
                report_type=report_type,
                from_date=from_date,
                to_date=to_date,
                report_data=current_data,
                llm_narrative=None,
                status="ready",
                sync_version=company_sync_version,
                generated_by=user_id,
                prompt_version=PROMPT_VERSION,
                model_name="none (pure data)",
                temperature=0.0,
                token_count=0,
                generation_duration_ms=0,
                prompt_text=None,
            )
            db.add(report_record)
            db.commit()
            db.refresh(report_record)

            return {
                "report_id": str(report_record.id),
                "report_type": report_record.report_type,
                "report_title": VALID_REPORT_TYPES["trial_balance"],
                "from_date": report_record.from_date.isoformat(),
                "to_date": report_record.to_date.isoformat(),
                "narrative": None,
                "report_data": report_record.report_data,
                "status": "ready",
                "is_cached": False,
                "generated_at": report_record.created_at.isoformat(),
                "company_name": company.name,
                "model_name": "none",
                "generation_duration_ms": 0,
            }

        # 4. For AI reports: gather previous comparison period data
        prev_from, prev_to = self._compute_previous_period(from_date, to_date)
        previous_data = self._gather_data_for_report(db, company_id, report_type, prev_from, prev_to)

        period_label = self._format_period_label(from_date, to_date)
        prev_period_label = self._format_period_label(prev_from, prev_to)

        # Detect if previous period has 0 data (Standalone Baseline Mode)
        is_first_year_baseline = self._check_is_zero_data(previous_data)

        # 5. Build prompt
        system_prompt, user_prompt = get_prompt(
            report_type=report_type,
            current_data=current_data,
            previous_data=previous_data,
            period_label=period_label,
            prev_period_label=prev_period_label,
            is_first_year_baseline=is_first_year_baseline,
        )

        full_prompt_log = f"=== SYSTEM PROMPT ===\n{system_prompt}\n\n=== USER PROMPT ===\n{user_prompt}"

        # 6. Call LLM
        llm_response = call_llm(system_prompt, user_prompt)

        # 7. Cache in DB
        report_record = GeneratedReport(
            company_id=company_id,
            report_type=report_type,
            from_date=from_date,
            to_date=to_date,
            report_data=current_data,
            llm_narrative=llm_response["text"],
            status="ready",
            sync_version=company_sync_version,
            generated_by=user_id,
            prompt_version=PROMPT_VERSION,
            model_name=llm_response["model_name"],
            temperature=llm_response["temperature"],
            token_count=llm_response["token_count"],
            generation_duration_ms=llm_response["duration_ms"],
            prompt_text=full_prompt_log,
        )
        db.add(report_record)
        db.commit()
        db.refresh(report_record)

        return {
            "report_id": str(report_record.id),
            "report_type": report_record.report_type,
            "report_title": VALID_REPORT_TYPES.get(report_record.report_type, report_record.report_type),
            "from_date": report_record.from_date.isoformat(),
            "to_date": report_record.to_date.isoformat(),
            "narrative": report_record.llm_narrative,
            "report_data": report_record.report_data,
            "status": "ready",
            "is_cached": False,
            "generated_at": report_record.created_at.isoformat(),
            "company_name": company.name,
            "model_name": report_record.model_name,
            "generation_duration_ms": report_record.generation_duration_ms,
        }

    def list_reports(self, db: Session, company_id: str) -> List[Dict[str, Any]]:
        """
        Returns list of all reports generated for a company.
        """
        reports = (
            db.query(GeneratedReport)
            .filter(GeneratedReport.company_id == company_id)
            .order_by(GeneratedReport.created_at.desc())
            .all()
        )

        return [
            {
                "report_id": str(r.id),
                "report_type": r.report_type,
                "report_title": VALID_REPORT_TYPES.get(r.report_type, r.report_type),
                "from_date": r.from_date.isoformat(),
                "to_date": r.to_date.isoformat(),
                "status": r.status,
                "generated_at": r.created_at.isoformat() if r.created_at else None,
                "model_name": r.model_name,
            }
            for r in reports
        ]

    def get_report(self, db: Session, report_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetches a single cached report by ID.
        """
        try:
            report_uuid = uuid.UUID(report_id)
        except ValueError:
            return None

        report = db.query(GeneratedReport).filter(GeneratedReport.id == report_uuid).first()
        if not report:
            return None

        company = db.query(Company).filter(Company.company_id == report.company_id).first()

        return {
            "report_id": str(report.id),
            "company_id": str(report.company_id),
            "company_name": company.name if company else "Company",
            "report_type": report.report_type,
            "report_title": VALID_REPORT_TYPES.get(report.report_type, report.report_type),
            "from_date": report.from_date.isoformat(),
            "to_date": report.to_date.isoformat(),
            "narrative": report.llm_narrative,
            "report_data": report.report_data,
            "status": report.status,
            "generated_at": report.created_at.isoformat() if report.created_at else None,
            "model_name": report.model_name,
            "generation_duration_ms": report.generation_duration_ms,
        }

    def _check_is_zero_data(self, data: Dict[str, Any]) -> bool:
        """Returns True if financial data dictionary is empty or contains zero transactions."""
        if not data:
            return True

        def _extract(val_obj):
            if isinstance(val_obj, dict):
                return float(val_obj.get("net_amount", 0.0) or val_obj.get("net_sales", 0.0) or val_obj.get("net_purchases", 0.0) or 0.0)
            elif isinstance(val_obj, (int, float)) and not isinstance(val_obj, bool):
                return float(val_obj)
            return 0.0

        sales = 0.0
        purchases = 0.0

        # Check trading or trading_summary
        trading = data.get("trading", {}) or data.get("trading_summary", {})
        if isinstance(trading, dict):
            sales += abs(_extract(trading.get("sales_accounts")) or _extract(trading.get("sales")))
            purchases += abs(_extract(trading.get("purchase_accounts")) or _extract(trading.get("purchases")))

        sales_summary = abs(_extract(data.get("sales_summary")))
        purchase_summary = abs(_extract(data.get("purchase_summary")))

        # Check expenses / sales ledgers
        expenses = data.get("expenses", []) or data.get("direct_expenses", {}) or data.get("indirect_expenses", {})
        sales_and_income = data.get("sales_and_income", {})

        if sales < 1 and purchases < 1 and sales_summary < 1 and purchase_summary < 1 and not expenses and not sales_and_income:
            return True

        return False



report_service = ReportService()
