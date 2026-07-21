import datetime
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.services.analytics_service import analytics_service
from app.models.ledger import Ledger
from app.models.group import Group
from app.models.company import Company
from app.models.tally_log import TallyXmlLog
from app.models.user_company import UserCompanyAssociation

EXCLUDED_VOUCHER_TYPES = ["Attendance", "Memorandum", "Optional", "Reversing Journal"]

class AuditService:
    def audit_company(
        self,
        db: Session,
        company_id: str,
        from_date: datetime.date,
        to_date: datetime.date
    ) -> Dict[str, Any]:
        """
        Performs a comprehensive 4-Tier Reconciliation & Data Integrity Audit:
        Tier 1: Trial Balance Parity (Total Debits vs Total Credits)
        Tier 2: Ground-Truth Cash Flow Parity (Calculated Net Cash Flow vs Bank/Cash Movement)
        Tier 3: P&L Formula Integrity (Trading Net Profit Formula Check)
        Tier 4: Group Hierarchy Parity (Parent Group Balances vs Sum of Child Ledgers)
        """
        discrepancies: List[Dict[str, Any]] = []

        # ----------------------------------------------------
        # TIER 1: TRIAL BALANCE PARITY CHECK
        # ----------------------------------------------------
        sql_op = """
        SELECT 
            COALESCE(SUM(CASE WHEN is_deemed_positive = TRUE THEN opening_balance ELSE 0 END), 0) as op_debit,
            COALESCE(SUM(CASE WHEN is_deemed_positive = FALSE THEN opening_balance ELSE 0 END), 0) as op_credit
        FROM ledgers
        WHERE company_id = :company_id AND is_deleted = FALSE;
        """
        op_row = db.execute(text(sql_op), {"company_id": company_id}).fetchone()
        op_debit = float(op_row[0]) if op_row else 0.0
        op_credit = float(op_row[1]) if op_row else 0.0

        sql_tx = """
        SELECT 
            COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END), 0) as total_debit,
            COALESCE(SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END), 0) as total_credit
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND v.date <= :to_date
          AND NOT (v.voucher_type = ANY(:excluded_types));
        """
        tx_row = db.execute(text(sql_tx), {
            "company_id": company_id,
            "to_date": to_date,
            "excluded_types": EXCLUDED_VOUCHER_TYPES
        }).fetchone()

        total_debits = (float(tx_row[0]) if tx_row else 0.0) + op_debit
        total_credits = (float(tx_row[1]) if tx_row else 0.0) + op_credit
        
        tb_diff = round(abs(total_debits - total_credits), 2)
        if tb_diff > 1.0:
            discrepancies.append({
                "category": "Trial Balance",
                "item_name": "Trial Balance Debit/Credit Imbalance",
                "calculated_amount": round(total_debits, 2),
                "expected_amount": round(total_credits, 2),
                "difference": tb_diff
            })

        # ----------------------------------------------------
        # TIER 2: GROUND-TRUTH CASH FLOW RECONCILIATION
        # ----------------------------------------------------
        cash_flow_data = analytics_service.get_cash_flow(db, company_id, from_date, to_date)
        calc_net_flow = float(cash_flow_data.get("net_flow", cash_flow_data.get("net_cash_flow", 0.0)))

        cash_bank_ledgers = analytics_service.get_group_ledgers(db, company_id, ["Cash-in-Hand", "Bank Accounts"])
        op_date = from_date - datetime.timedelta(days=1)
        cash_bank_op = analytics_service.get_ledger_balance(db, company_id, cash_bank_ledgers, op_date)
        cash_bank_cl = analytics_service.get_ledger_balance(db, company_id, cash_bank_ledgers, to_date)
        
        ground_truth_net_flow = cash_bank_cl - cash_bank_op
        cash_flow_diff = round(abs(calc_net_flow - ground_truth_net_flow), 2)

        if cash_flow_diff > 1.0:
            discrepancies.append({
                "category": "Cash Flow Ground Truth",
                "item_name": "Net Cash Flow vs. Bank/Cash Movement",
                "calculated_amount": round(calc_net_flow, 2),
                "expected_amount": round(ground_truth_net_flow, 2),
                "difference": cash_flow_diff
            })

        # ----------------------------------------------------
        # TIER 3: P&L FORMULA INTEGRITY CHECK
        # ----------------------------------------------------
        trading_data = analytics_service.get_trading_details(db, company_id, from_date, to_date)
        net_profit = float(trading_data.get("net_profit", 0.0))
        sales = float(trading_data.get("sales_accounts", 0.0))
        purchases = float(trading_data.get("purchase_accounts", 0.0))
        dir_exp = float(trading_data.get("direct_expenses", 0.0))
        dir_inc = float(trading_data.get("direct_incomes", 0.0))
        indir_exp = float(trading_data.get("indirect_expenses", 0.0))
        indir_inc = float(trading_data.get("indirect_incomes", 0.0))
        op_stock = float(trading_data.get("opening_stock", 0.0))
        cl_stock = float(trading_data.get("closing_stock", 0.0))

        gross_profit_expected = (sales + dir_inc + cl_stock) - (op_stock + purchases + dir_exp)
        net_profit_expected = gross_profit_expected + indir_inc - indir_exp

        pl_formula_diff = round(abs(net_profit - net_profit_expected), 2)
        if pl_formula_diff > 1.0:
            discrepancies.append({
                "category": "P&L Integrity",
                "item_name": "Net Profit Formula Calculation",
                "calculated_amount": round(net_profit, 2),
                "expected_amount": round(net_profit_expected, 2),
                "difference": pl_formula_diff
            })

        # ----------------------------------------------------
        # TIER 4: GROUP HIERARCHY PARITY CHECK
        # ----------------------------------------------------
        key_groups = ["Sundry Debtors", "Sundry Creditors", "Current Assets", "Current Liabilities"]
        for g_name in key_groups:
            g_ledgers = analytics_service.get_group_ledgers(db, company_id, [g_name])
            if g_ledgers:
                group_bal = analytics_service.get_ledger_balance(db, company_id, g_ledgers, to_date)
                batch_bals = analytics_service.get_batch_ledger_balances(db, company_id, g_ledgers, to_date)
                sum_indiv = sum(batch_bals.values())
                diff = round(abs(group_bal - sum_indiv), 2)
                if diff > 1.0:
                    discrepancies.append({
                        "category": "Group Math",
                        "item_name": f"{g_name} Group Sum vs Child Ledgers",
                        "calculated_amount": round(group_bal, 2),
                        "expected_amount": round(sum_indiv, 2),
                        "difference": diff
                    })

        is_verified = len(discrepancies) == 0

        return {
            "is_verified": is_verified,
            "company_id": company_id,
            "from_date": str(from_date),
            "to_date": str(to_date),
            "trial_balance_diff": tb_diff,
            "cash_flow_diff": cash_flow_diff,
            "pl_formula_diff": pl_formula_diff,
            "discrepancy_count": len(discrepancies),
            "discrepancies": discrepancies,
            "audited_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
        }

audit_service = AuditService()
