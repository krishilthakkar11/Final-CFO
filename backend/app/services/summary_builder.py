import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List

from app.services.analytics_service import EXCLUDED_VOUCHER_TYPES

class SummaryBuilder:
    def rebuild_monthly_summaries(self, db: Session, company_id: str) -> int:
        """
        Full rebuild: Deletes all monthly summaries for a company and recalculates
        from raw ledger_entries + vouchers. Used after full Tally sync.
        """
        # 1. Delete existing summaries for this company
        db.execute(
            text("DELETE FROM monthly_ledger_summary WHERE company_id = :company_id"),
            {"company_id": company_id}
        )
        
        # 2. Insert fresh monthly totals
        insert_sql = """
        INSERT INTO monthly_ledger_summary (
            id, company_id, ledger_name, year_month, total_debit, total_credit, voucher_count, created_at, updated_at
        )
        SELECT 
            gen_random_uuid(),
            :company_id,
            le.ledger_name,
            DATE_TRUNC('month', v.date)::date AS year_month,
            COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END), 0) AS total_debit,
            COALESCE(SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END), 0) AS total_credit,
            COUNT(DISTINCT v.voucher_id) AS voucher_count,
            NOW(),
            NOW()
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND NOT (v.voucher_type = ANY(:excluded_types))
        GROUP BY le.ledger_name, DATE_TRUNC('month', v.date)::date;
        """
        
        result = db.execute(text(insert_sql), {
            "company_id": company_id,
            "excluded_types": EXCLUDED_VOUCHER_TYPES
        })
        db.commit()
        return result.rowcount

    def rebuild_affected_months(self, db: Session, company_id: str, affected_months: List[datetime.date]) -> int:
        """
        Incremental rebuild: Deletes and recalculates summaries ONLY for the specified
        months (first day of each month) for a company. Used after incremental Tally sync.
        """
        if not affected_months:
            return 0
            
        # Normalize affected_months to first day of month
        norm_months = [m.replace(day=1) for m in affected_months]
        
        # 1. Delete summaries for the affected months
        db.execute(
            text("""
            DELETE FROM monthly_ledger_summary 
            WHERE company_id = :company_id AND year_month = ANY(:months)
            """),
            {"company_id": company_id, "months": norm_months}
        )
        
        # 2. Insert fresh totals for affected months
        insert_sql = """
        INSERT INTO monthly_ledger_summary (
            id, company_id, ledger_name, year_month, total_debit, total_credit, voucher_count, created_at, updated_at
        )
        SELECT 
            gen_random_uuid(),
            :company_id,
            le.ledger_name,
            DATE_TRUNC('month', v.date)::date AS year_month,
            COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END), 0) AS total_debit,
            COALESCE(SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END), 0) AS total_credit,
            COUNT(DISTINCT v.voucher_id) AS voucher_count,
            NOW(),
            NOW()
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND DATE_TRUNC('month', v.date)::date = ANY(:months)
          AND NOT (v.voucher_type = ANY(:excluded_types))
        GROUP BY le.ledger_name, DATE_TRUNC('month', v.date)::date;
        """
        
        result = db.execute(text(insert_sql), {
            "company_id": company_id,
            "months": norm_months,
            "excluded_types": EXCLUDED_VOUCHER_TYPES
        })
        db.commit()
        return result.rowcount

summary_builder = SummaryBuilder()
