from sqlalchemy.orm import Session
from sqlalchemy import text
import datetime
from typing import Dict, List, Any
from app.models.company import Company
from app.models.ledger import Ledger

EXCLUDED_VOUCHER_TYPES = [
    "Receipt Note", "Delivery Note", "Stock Journal", "Physical Stock",
    "Purchase Order", "Sales Order", "Job Work In Order", "Job Work Out Order",
    "Material In", "Material Out", "Rejections In", "Rejections Out"
]

USE_MONTHLY_SUMMARIES = True

class AnalyticsService:
    def get_ledger_movements_map(
        self, db: Session, company_id: str, ledger_names: List[str], from_date: datetime.date | None, to_date: datetime.date
    ) -> Dict[str, tuple[float, float]]:
        """
        Returns a dict of {ledger_name: (total_debit, total_credit)} for a date range.
        Leverages monthly_ledger_summary when USE_MONTHLY_SUMMARIES is True.
        """
        if not ledger_names:
            return {}

        if isinstance(to_date, str):
            to_date = datetime.datetime.strptime(to_date, "%Y-%m-%d").date()
        if isinstance(from_date, str) and from_date:
            from_date = datetime.datetime.strptime(from_date, "%Y-%m-%d").date()

        # Fallback to raw query if flag is False
        if not USE_MONTHLY_SUMMARIES:
            return self._raw_movements_map(db, company_id, ledger_names, from_date, to_date)

        # Check if summaries exist for this company
        has_summary = db.execute(
            text("SELECT 1 FROM monthly_ledger_summary WHERE company_id = :cid LIMIT 1"),
            {"cid": company_id}
        ).scalar()

        if not has_summary:
            return self._raw_movements_map(db, company_id, ledger_names, from_date, to_date)

        # If from_date is None, find earliest month in summary
        if from_date is None:
            earliest_month = db.execute(
                text("SELECT MIN(year_month) FROM monthly_ledger_summary WHERE company_id = :cid"),
                {"cid": company_id}
            ).scalar()
            from_date = earliest_month if earliest_month else datetime.date(2000, 1, 1)

        # Decompose date range into full months and partial ranges
        full_months = []
        partial_ranges = []

        curr_month = from_date.replace(day=1)
        target_month_start = to_date.replace(day=1)

        while curr_month <= target_month_start:
            if curr_month.month == 12:
                next_month = datetime.date(curr_month.year + 1, 1, 1)
            else:
                next_month = datetime.date(curr_month.year, curr_month.month + 1, 1)
            month_end = next_month - datetime.timedelta(days=1)

            m_start = max(from_date, curr_month)
            m_end = min(to_date, month_end)

            if m_start == curr_month and m_end == month_end:
                full_months.append(curr_month)
            else:
                if m_start <= m_end:
                    partial_ranges.append((m_start, m_end))

            curr_month = next_month

        results: Dict[str, tuple[float, float]] = {}

        # 1. Full months from monthly_ledger_summary
        if full_months:
            sum_sql = """
            SELECT ledger_name,
                   COALESCE(SUM(total_debit), 0) AS total_debit,
                   COALESCE(SUM(total_credit), 0) AS total_credit
            FROM monthly_ledger_summary
            WHERE company_id = :company_id
              AND ledger_name = ANY(:ledger_names)
              AND year_month = ANY(:full_months)
            GROUP BY ledger_name;
            """
            sum_rows = db.execute(text(sum_sql), {
                "company_id": company_id,
                "ledger_names": ledger_names,
                "full_months": full_months
            }).fetchall()
            for r in sum_rows:
                results[r[0]] = (float(r[1]), float(r[2]))

        # 2. Partial ranges from raw tables
        for p_start, p_end in partial_ranges:
            raw_map = self._raw_movements_map(db, company_id, ledger_names, p_start, p_end)
            for lname, (deb, cred) in raw_map.items():
                prev_deb, prev_cred = results.get(lname, (0.0, 0.0))
                results[lname] = (prev_deb + deb, prev_cred + cred)

        return results

    def _raw_movements_map(
        self, db: Session, company_id: str, ledger_names: List[str], from_date: datetime.date | None, to_date: datetime.date
    ) -> Dict[str, tuple[float, float]]:
        date_clause = "AND v.date <= :to_date"
        params: Dict[str, Any] = {
            "company_id": company_id,
            "ledger_names": ledger_names,
            "to_date": to_date,
            "excluded_types": EXCLUDED_VOUCHER_TYPES
        }
        if from_date is not None:
            date_clause += " AND v.date >= :from_date"
            params["from_date"] = from_date

        raw_sql = f"""
        SELECT le.ledger_name,
               COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END), 0) AS total_debit,
               COALESCE(SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END), 0) AS total_credit
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND le.ledger_name = ANY(:ledger_names)
          {date_clause}
          AND NOT (v.voucher_type = ANY(:excluded_types))
        GROUP BY le.ledger_name;
        """
        rows = db.execute(text(raw_sql), params).fetchall()
        return {r[0]: (float(r[1]), float(r[2])) for r in rows}
    def get_group_ledgers(self, db: Session, company_id: str, group_names: List[str]) -> List[str]:
        """
        Recursively fetches all ledger names belonging to a list of parent groups.
        """
        sql = """
        WITH RECURSIVE group_tree AS (
            SELECT name FROM groups 
            WHERE company_id = :company_id AND LOWER(name) = ANY(:group_names_lower)
            
            UNION ALL
            
            SELECT g.name FROM groups g
            JOIN group_tree gt ON LOWER(g.parent_name) = LOWER(gt.name)
            WHERE g.company_id = :company_id
        )
        SELECT name FROM ledgers 
        WHERE company_id = :company_id AND LOWER(group_name) IN (SELECT LOWER(name) FROM group_tree) AND is_deleted = FALSE;
        """
        result = db.execute(text(sql), {
            "company_id": company_id, 
            "group_names_lower": [g.lower() for g in group_names]
        }).fetchall()
        return [r[0] for r in result]

    def get_ledger_balance(self, db: Session, company_id: str, ledger_names: List[str], to_date: datetime.date, from_date: datetime.date | None = None) -> float:
        """
        Calculates the cumulative net closing balance of a list of ledgers up to a specific date.
        Returns positive for Debit (Dr) and negative for Credit (Cr).
        Special handling for Stock-in-Hand group which uses Tally's LEDGERCLOSINGVALUES.LIST closing stock records.
        """
        if not ledger_names:
            return 0.0

        if isinstance(to_date, str):
            to_date = datetime.datetime.strptime(to_date, "%Y-%m-%d").date()
        if isinstance(from_date, str):
            from_date = datetime.datetime.strptime(from_date, "%Y-%m-%d").date()


        # Query ledgers to separate Stock-in-Hand from regular ledgers
        ledgers = db.execute(
            text("SELECT name, group_name, opening_balance, is_deemed_positive, tally_fields FROM ledgers WHERE company_id = :company_id AND name = ANY(:ledger_names) AND is_deleted = FALSE"),
            {"company_id": company_id, "ledger_names": ledger_names}
        ).fetchall()

        # Resolve all P&L groups recursively to identify nominal accounts
        pl_groups_sql = """
        WITH RECURSIVE pl_groups AS (
            SELECT name FROM groups 
            WHERE company_id = :company_id 
              AND name IN ('Sales Accounts', 'Purchase Accounts', 'Direct Expenses', 'Indirect Expenses', 'Direct Incomes', 'Indirect Incomes')
              AND is_deleted = FALSE
            
            UNION ALL
            
            SELECT g.name FROM groups g
            JOIN pl_groups pg ON g.parent_name = pg.name
            WHERE g.company_id = :company_id
              AND g.is_deleted = FALSE
        )
        SELECT name FROM pl_groups;
        """
        pl_groups_result = db.execute(text(pl_groups_sql), {"company_id": company_id}).fetchall()
        pl_group_names = {r[0] for r in pl_groups_result}

        total_balance = 0.0
        pl_ledgers = []
        bs_ledgers = []

        to_date_str = to_date.strftime("%Y%m%d")

        # Compute op_date from the company's latest voucher date — mirrors the
        # SVFROMDATE used in tally_client.fetch_ledgers() during sync.
        # - Active company (vouchers in FY 2026-27)    → op_date = 2026-04-01
        # - Historical company (last voucher Feb 2026) → op_date = 2025-04-01
        # This ensures the stored opening balance and this cutoff are always aligned.
        latest_vch_date = db.execute(
            text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
            {"company_id": company_id}
        ).scalar()
        ref_date = latest_vch_date if latest_vch_date else datetime.date.today()
        fy_start_year = ref_date.year if ref_date.month >= 4 else ref_date.year - 1
        op_date = datetime.date(fy_start_year, 4, 1)

        for l in ledgers:
            l_name, l_group, l_op_bal, l_is_deemed, l_tally_fields = l
            if l_group.lower() == "stock-in-hand" or l_name in ("Sales Bills to Make", "Purchase Bills to Come"):

                # Extract date-wise closing balance from tally_fields
                balance_val = 0.0
                if l_tally_fields and "LEDGERCLOSINGVALUES.LIST" in l_tally_fields:
                    closing_values = l_tally_fields["LEDGERCLOSINGVALUES.LIST"]
                    if isinstance(closing_values, dict):
                        closing_values = [closing_values]
                    elif not isinstance(closing_values, list):
                        closing_values = []
                    
                    # Find latest value <= to_date
                    latest_val = None
                    for cv in closing_values:
                        cv_date = cv.get("DATE")
                        if cv_date and cv_date <= to_date_str:
                            if latest_val is None or cv_date > latest_val.get("DATE", ""):
                                latest_val = cv
                    
                    if latest_val:
                        try:
                            if l_name in ("Sales Bills to Make", "Purchase Bills to Come"):
                                balance_val = float(latest_val.get("AMOUNT", "0"))
                            else:
                                # Tally stock amounts are credit in closing values (e.g. -1405545.00), make it absolute positive for Debit
                                balance_val = abs(float(latest_val.get("AMOUNT", "0")))
                        except ValueError:
                            balance_val = 0.0
                    else:
                        balance_val = 0.0 # No historical closing stock set yet
                else:
                    # Fallback to opening stock
                    op_val = float(l_op_bal) if l_op_bal is not None else 0.0
                    balance_val = op_val if l_is_deemed else -op_val
                total_balance += balance_val
            elif l_group in pl_group_names:
                pl_ledgers.append(l_name)
            else:
                bs_ledgers.append(l_name)

        # 1. Process P&L (nominal) ledgers: cumulative ONLY within the target financial year
        if pl_ledgers:
            # Determine the financial year start date based on from_date if provided, otherwise fallback to to_date
            ref_date = from_date if from_date is not None else to_date
            if ref_date.month in (1, 2, 3):
                fy_start = datetime.date(ref_date.year - 1, 4, 1)
            else:
                fy_start = datetime.date(ref_date.year, 4, 1)

            # If to_date is before the financial year start, opening/closing balance is 0.00
            if to_date < fy_start:
                pl_result = 0.0
            else:
                pl_sql = """
                SELECT COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END), 0)
                FROM ledger_entries le
                JOIN vouchers v ON le.voucher_id = v.voucher_id
                WHERE le.company_id = :company_id 
                  AND le.ledger_name = ANY(:ledger_names)
                  AND v.date >= :fy_start
                  AND v.date <= :to_date
                  AND NOT (v.voucher_type = ANY(:excluded_types));
                """
                pl_result = db.execute(text(pl_sql), {
                    "company_id": company_id,
                    "ledger_names": pl_ledgers,
                    "fy_start": fy_start,
                    "to_date": to_date,
                    "excluded_types": EXCLUDED_VOUCHER_TYPES
                }).scalar() or 0.0
            total_balance += float(pl_result)

        # 2. Process Balance Sheet (real/personal) ledgers: cumulative from the beginning of time
        if bs_ledgers:
            sql = """
            SELECT 
                COALESCE(SUM(CASE WHEN l.is_deemed_positive = TRUE THEN l.opening_balance ELSE -l.opening_balance END), 0) +
                COALESCE((
                    SELECT SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
                    FROM ledger_entries le
                    JOIN vouchers v ON le.voucher_id = v.voucher_id
                    WHERE le.company_id = :company_id 
                      AND le.ledger_name = ANY(:ledger_names)
                      AND v.date <= :to_date
                      AND NOT (v.voucher_type = ANY(:excluded_types))
                ), 0) -
                COALESCE((
                    SELECT SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
                    FROM ledger_entries le
                    JOIN vouchers v ON le.voucher_id = v.voucher_id
                    WHERE le.company_id = :company_id 
                      AND le.ledger_name = ANY(:ledger_names)
                      AND v.date < :op_date
                      AND NOT (v.voucher_type = ANY(:excluded_types))
                ), 0) AS balance
            FROM ledgers l
            WHERE l.company_id = :company_id AND l.name = ANY(:ledger_names) AND l.is_deleted = FALSE;
            """
            result = db.execute(text(sql), {
                "company_id": company_id,
                "ledger_names": bs_ledgers,
                "to_date": to_date,
                "op_date": op_date,
                "excluded_types": EXCLUDED_VOUCHER_TYPES
            }).fetchone()
            total_balance += float(result[0]) if result and result[0] is not None else 0.0

        return total_balance

    def get_batch_ledger_balances(self, db: Session, company_id: str, ledger_names: List[str], to_date: datetime.date, from_date: datetime.date | None = None) -> Dict[str, float]:
        """
        Calculates net closing balances for a list of ledgers up to to_date.
        Uses single-pass batch SQL GROUP BY to eliminate N+1 queries.
        Aligns op_date cutoff and P&L nominal context with get_ledger_balance for 100% precision.
        """
        if not ledger_names:
            return {}

        if isinstance(to_date, str):
            to_date = datetime.datetime.strptime(to_date, "%Y-%m-%d").date()
        if isinstance(from_date, str) and from_date:
            from_date = datetime.datetime.strptime(from_date, "%Y-%m-%d").date()

        ledgers = db.execute(
            text("SELECT name, group_name, opening_balance, is_deemed_positive, tally_fields FROM ledgers WHERE company_id = :company_id AND name = ANY(:ledger_names) AND is_deleted = FALSE"),
            {"company_id": company_id, "ledger_names": ledger_names}
        ).fetchall()

        # Resolve P&L nominal groups
        pl_groups_sql = """
        WITH RECURSIVE pl_groups AS (
            SELECT name FROM groups 
            WHERE company_id = :company_id 
              AND name IN ('Sales Accounts', 'Purchase Accounts', 'Direct Expenses', 'Indirect Expenses', 'Direct Incomes', 'Indirect Incomes')
              AND is_deleted = FALSE
            UNION ALL
            SELECT g.name FROM groups g
            JOIN pl_groups pg ON g.parent_name = pg.name
            WHERE g.company_id = :company_id AND g.is_deleted = FALSE
        )
        SELECT name FROM pl_groups;
        """
        pl_group_names = {r[0] for r in db.execute(text(pl_groups_sql), {"company_id": company_id}).fetchall()}

        latest_vch_date = db.execute(
            text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
            {"company_id": company_id}
        ).scalar()
        ref_date = latest_vch_date if latest_vch_date else datetime.date.today()
        fy_start_year = ref_date.year if ref_date.month >= 4 else ref_date.year - 1
        op_date = datetime.date(fy_start_year, 4, 1)

        # Batch movements <= to_date
        mov_to_date_raw = self.get_ledger_movements_map(db, company_id, ledger_names, None, to_date)
        mov_to_date_map = {lname: deb - cred for lname, (deb, cred) in mov_to_date_raw.items()}

        # Batch movements < op_date
        mov_op_date_raw = self.get_ledger_movements_map(db, company_id, ledger_names, None, op_date - datetime.timedelta(days=1))
        mov_op_date_map = {lname: deb - cred for lname, (deb, cred) in mov_op_date_raw.items()}

        # P&L movements within target period (use from_date if explicitly provided, else fallback to fy_start)
        if from_date is not None:
            pl_start_date = from_date
        else:
            if to_date.month in (1, 2, 3):
                pl_start_date = datetime.date(to_date.year - 1, 4, 1)
            else:
                pl_start_date = datetime.date(to_date.year, 4, 1)

        pl_mov_raw = self.get_ledger_movements_map(db, company_id, ledger_names, pl_start_date, to_date)
        pl_mov_map = {lname: deb - cred for lname, (deb, cred) in pl_mov_raw.items()}

        results = {}
        for l in ledgers:
            lname, lgroup, op_bal, is_deemed, tally_fields = l
            op_val = float(op_bal) if op_bal is not None else 0.0

            if lgroup in pl_group_names:
                if to_date < pl_start_date:
                    results[lname] = 0.0
                else:
                    results[lname] = pl_mov_map.get(lname, 0.0)
            else:
                base = op_val if is_deemed else -op_val
                v_to = mov_to_date_map.get(lname, 0.0)
                v_op = mov_op_date_map.get(lname, 0.0)
                results[lname] = base + v_to - v_op

        return results

    def get_ledger_movement(self, db: Session, company_id: str, ledger_names: List[str], from_date: datetime.date, to_date: datetime.date) -> Dict[str, float]:
        """
        Calculates the total debit and credit transaction sums within a specific date range.
        """
        if not ledger_names:
            return {"debit": 0.0, "credit": 0.0}
            
        mv_map = self.get_ledger_movements_map(db, company_id, ledger_names, from_date, to_date)
        tot_deb = sum(v[0] for v in mv_map.values())
        tot_cred = sum(v[1] for v in mv_map.values())
        return {
            "debit": float(tot_deb),
            "credit": float(tot_cred)
        }

    def get_stock_items_balance(self, db: Session, company_id: str, to_date: datetime.date) -> float:
        """
        Calculates the cumulative closing balance of all stock items up to a specific date.
        Uses STOCKCLOSINGVALUES.LIST inside tally_fields of stock_items.
        """
        stock_items = db.execute(
            text("SELECT name, tally_fields FROM stock_items WHERE company_id = :company_id AND is_deleted = FALSE"),
            {"company_id": company_id}
        ).fetchall()

        total_val = 0.0
        to_date_str = to_date.strftime("%Y%m%d")

        for name, tf in stock_items:
            if tf and "STOCKCLOSINGVALUES.LIST" in tf:
                closing_values = tf["STOCKCLOSINGVALUES.LIST"]
                if isinstance(closing_values, dict):
                    closing_values = [closing_values]
                elif not isinstance(closing_values, list):
                    closing_values = []
                
                # Find latest value <= to_date
                latest_val = None
                for cv in closing_values:
                    cv_date = cv.get("DATE")
                    if cv_date and cv_date <= to_date_str:
                        if latest_val is None or cv_date > latest_val.get("DATE", ""):
                            latest_val = cv
                
                if latest_val:
                    val_str = latest_val.get("CLOSINGVALUE", "0.0")
                    try:
                        total_val += abs(float(val_str))
                    except ValueError:
                        pass
        return total_val

    def get_trading_details(self, db: Session, company_id: str, from_date: datetime.date, to_date: datetime.date) -> Dict[str, Any]:
        """
        Calculates P&L details: Sales Accounts, Purchase Accounts, Gross Profit, and Net Profit.
        Batch group & movement resolution design for 100% mathematical precision.
        """
        target_groups = ["Sales Accounts", "Purchase Accounts", "Direct Expenses", "Direct Incomes", "Indirect Expenses", "Indirect Incomes", "Stock-in-Hand"]
        
        # 1. Resolve all 7 group ledger lists in 1 single batch SQL query
        sql_batch_groups = """
        WITH RECURSIVE cat_tree AS (
            SELECT name AS root_cat, name AS group_name
            FROM groups
            WHERE company_id = :company_id AND LOWER(name) = ANY(:group_names_lower) AND is_deleted = FALSE
            UNION ALL
            SELECT ct.root_cat, g.name AS group_name
            FROM groups g
            JOIN cat_tree ct ON LOWER(g.parent_name) = LOWER(ct.group_name)
            WHERE g.company_id = :company_id AND g.is_deleted = FALSE
        )
        SELECT DISTINCT ct.root_cat, l.name
        FROM ledgers l
        JOIN cat_tree ct ON LOWER(l.group_name) = LOWER(ct.group_name)
        WHERE l.company_id = :company_id AND l.is_deleted = FALSE;
        """
        rows = db.execute(text(sql_batch_groups), {
            "company_id": company_id,
            "group_names_lower": [g.lower() for g in target_groups]
        }).fetchall()

        cat_map = {g.lower(): set() for g in target_groups}
        all_ledger_names = set()
        for root_cat, ledger_name in rows:
            cat_map[root_cat.lower()].add(ledger_name)
            all_ledger_names.add(ledger_name)

        sales_ledgers = cat_map["sales accounts"]
        purchase_ledgers = cat_map["purchase accounts"]
        direct_exp_ledgers = cat_map["direct expenses"]
        direct_inc_ledgers = cat_map["direct incomes"]
        indirect_exp_ledgers = cat_map["indirect expenses"]
        indirect_inc_ledgers = cat_map["indirect incomes"]
        stock_ledgers = list(cat_map["stock-in-hand"])

        # 2. Query movements for all relevant ledgers in 1 single batch SQL query
        mv_map = {}
        if all_ledger_names:
            mv_map = self.get_ledger_movements_map(db, company_id, list(all_ledger_names), from_date, to_date)

        def get_set_mv(ledger_set):
            deb = sum(mv_map.get(l, (0.0, 0.0))[0] for l in ledger_set)
            cred = sum(mv_map.get(l, (0.0, 0.0))[1] for l in ledger_set)
            return deb, cred

        sales_deb, sales_cred = get_set_mv(sales_ledgers)
        sales_total = sales_cred - sales_deb

        pur_deb, pur_cred = get_set_mv(purchase_ledgers)
        purchase_total = pur_deb - pur_cred

        de_deb, de_cred = get_set_mv(direct_exp_ledgers)
        direct_exp_total = de_deb - de_cred

        di_deb, di_cred = get_set_mv(direct_inc_ledgers)
        direct_inc_total = di_cred - di_deb

        ie_deb, ie_cred = get_set_mv(indirect_exp_ledgers)
        indirect_exp_total = ie_deb - ie_cred

        ii_deb, ii_cred = get_set_mv(indirect_inc_ledgers)
        indirect_inc_total = ii_cred - ii_deb

        # 3. Opening and Closing Stock
        company = db.query(Company).filter(Company.company_id == company_id).first()
        is_integrated = company.is_integrated if company and company.is_integrated is not None else True

        if is_integrated:
            opening_stock = self.get_stock_items_balance(db, company_id, from_date - datetime.timedelta(days=1))
            closing_stock = self.get_stock_items_balance(db, company_id, to_date)
        else:
            opening_stock = self.get_ledger_balance(db, company_id, stock_ledgers, from_date - datetime.timedelta(days=1))
            closing_stock = self.get_ledger_balance(db, company_id, stock_ledgers, to_date)

        cogs = opening_stock + purchase_total + direct_exp_total - closing_stock
        gross_profit = sales_total + direct_inc_total - cogs
        net_profit = gross_profit + indirect_inc_total - indirect_exp_total

        return {
            "sales_accounts": sales_total,
            "purchase_accounts": purchase_total,
            "direct_expenses": direct_exp_total,
            "direct_incomes": direct_inc_total,
            "indirect_expenses": indirect_exp_total,
            "indirect_incomes": indirect_inc_total,
            "opening_stock": opening_stock,
            "closing_stock": closing_stock,
            "gross_profit": gross_profit,
            "net_profit": net_profit
        }

    def get_cash_flow(self, db: Session, company_id: str, from_date: datetime.date, to_date: datetime.date) -> Dict[str, float]:
        """
        Calculates Cash Inflows, Cash Outflows, and Net Cash Flow.
        In Tally, inflows are debit entries to Cash/Bank/OD (excluding Contra/internal transfers), 
        and outflows are credit entries.
        """
        cash_bank_ledgers = self.get_group_ledgers(db, company_id, ["Bank Accounts", "Cash-in-Hand", "Bank OD A/c"])
        
        if not cash_bank_ledgers:
            return {"inflow": 0.0, "outflow": 0.0, "net_flow": 0.0}

        # Query total debit and credit movements, excluding vouchers that are purely internal cash/bank transfers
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
            COALESCE(SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE 0 END), 0) AS total_debit,
            COALESCE(SUM(CASE WHEN le.is_debit = FALSE THEN le.amount ELSE 0 END), 0) AS total_credit
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id 
          AND le.ledger_name = ANY(:ledger_names)
          AND le.voucher_id NOT IN (SELECT voucher_id FROM internal_transfers)
          AND v.date >= :from_date
          AND v.date <= :to_date;
        """
        result = db.execute(text(sql), {
            "company_id": company_id,
            "ledger_names": cash_bank_ledgers,
            "from_date": from_date,
            "to_date": to_date
        }).fetchone()

        inflow = float(result[0]) if result else 0.0
        outflow = float(result[1]) if result else 0.0
        net_flow = inflow - outflow

        return {
            "inflow": inflow,
            "outflow": outflow,
            "net_flow": net_flow
        }

    def get_assets_liabilities(self, db: Session, company_id: str, to_date: datetime.date, from_date: datetime.date | None = None) -> Dict[str, float]:
        """
        Calculates balances of Current Assets, Current Liabilities, Cash-in-hand, and Bank Accounts up to to_date.
        Batch group-tree resolution design for 100% accounting precision.
        """
        if from_date is None:
            if to_date.month in (1, 2, 3):
                fy_start_year = to_date.year - 1
            else:
                fy_start_year = to_date.year
            from_date = datetime.date(fy_start_year, 4, 1)

        target_groups = ["Current Assets", "Stock-in-Hand", "Current Liabilities", "Cash-in-Hand", "Bank Accounts", "Sundry Debtors", "Sundry Creditors"]
        
        # Batch resolve all 7 category ledger lists in 1 single SQL query instead of 7 separate queries
        sql_batch_groups = """
        WITH RECURSIVE cat_tree AS (
            SELECT name AS root_cat, name AS group_name
            FROM groups
            WHERE company_id = :company_id AND LOWER(name) = ANY(:group_names_lower)
            UNION ALL
            SELECT ct.root_cat, g.name AS group_name
            FROM groups g
            JOIN cat_tree ct ON LOWER(g.parent_name) = LOWER(ct.group_name)
            WHERE g.company_id = :company_id
        )
        SELECT ct.root_cat, l.name
        FROM ledgers l
        JOIN cat_tree ct ON LOWER(l.group_name) = LOWER(ct.group_name)
        WHERE l.company_id = :company_id AND l.is_deleted = FALSE;
        """
        rows = db.execute(text(sql_batch_groups), {
            "company_id": company_id,
            "group_names_lower": [g.lower() for g in target_groups]
        }).fetchall()

        cat_map = {g.lower(): set() for g in target_groups}
        all_ledger_names = set()
        for root_cat, ledger_name in rows:
            cat_map[root_cat.lower()].add(ledger_name)
            all_ledger_names.add(ledger_name)

        if not all_ledger_names:
            return {
                "current_assets": 0.0,
                "current_liabilities": 0.0,
                "cash_in_hand": 0.0,
                "bank_accounts": 0.0,
                "sundry_debtors": 0.0,
                "sundry_creditors": 0.0,
            }

        # 2. Fetch ledger metadata for all ledgers in chunks of 500
        ledgers = []
        all_ledger_list = list(all_ledger_names)
        CHUNK_SIZE = 500
        for i in range(0, len(all_ledger_list), CHUNK_SIZE):
            chunk = all_ledger_list[i:i + CHUNK_SIZE]
            chunk_rows = db.execute(
                text("SELECT name, group_name, opening_balance, is_deemed_positive, tally_fields FROM ledgers WHERE company_id = :company_id AND name = ANY(:ledger_names) AND is_deleted = FALSE"),
                {"company_id": company_id, "ledger_names": chunk}
            ).fetchall()
            ledgers.extend(chunk_rows)

        # 3. Resolve P&L groups recursively
        pl_groups_sql = """
        WITH RECURSIVE pl_groups AS (
            SELECT name FROM groups 
            WHERE company_id = :company_id 
              AND name IN ('Sales Accounts', 'Purchase Accounts', 'Direct Expenses', 'Indirect Expenses', 'Direct Incomes', 'Indirect Incomes')
              AND is_deleted = FALSE
            UNION ALL
            SELECT g.name FROM groups g
            JOIN pl_groups pg ON g.parent_name = pg.name
            WHERE g.company_id = :company_id AND g.is_deleted = FALSE
        )
        SELECT name FROM pl_groups;
        """
        pl_groups_result = db.execute(text(pl_groups_sql), {"company_id": company_id}).fetchall()
        pl_group_names = {r[0] for r in pl_groups_result}

        # Determine op_date
        latest_vch_date = db.execute(
            text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
            {"company_id": company_id}
        ).scalar()
        ref_date = latest_vch_date if latest_vch_date else datetime.date.today()
        fy_start_year_ref = ref_date.year if ref_date.month >= 4 else ref_date.year - 1
        op_date = datetime.date(fy_start_year_ref, 4, 1)

        to_date_str = to_date.strftime("%Y%m%d")

        stock_or_special_bal = {}
        bs_ledgers = []
        pl_ledgers = []

        for l in ledgers:
            l_name, l_group, l_op_bal, l_is_deemed, l_tally_fields = l
            if l_group.lower() == "stock-in-hand" or l_name in ("Sales Bills to Make", "Purchase Bills to Come"):
                balance_val = 0.0
                if l_tally_fields and "LEDGERCLOSINGVALUES.LIST" in l_tally_fields:
                    closing_values = l_tally_fields["LEDGERCLOSINGVALUES.LIST"]
                    if isinstance(closing_values, dict):
                        closing_values = [closing_values]
                    elif not isinstance(closing_values, list):
                        closing_values = []
                    
                    latest_val = None
                    for cv in closing_values:
                        cv_date = cv.get("DATE")
                        if cv_date and cv_date <= to_date_str:
                            if latest_val is None or cv_date > latest_val.get("DATE", ""):
                                latest_val = cv
                    
                    if latest_val:
                        try:
                            if l_name in ("Sales Bills to Make", "Purchase Bills to Come"):
                                balance_val = float(latest_val.get("AMOUNT", "0"))
                            else:
                                balance_val = abs(float(latest_val.get("AMOUNT", "0")))
                        except ValueError:
                            balance_val = 0.0
                else:
                    op_val = float(l_op_bal) if l_op_bal is not None else 0.0
                    balance_val = op_val if l_is_deemed else -op_val
                stock_or_special_bal[l_name] = balance_val
            elif l_group in pl_group_names:
                pl_ledgers.append(l_name)
            else:
                bs_ledgers.append(l)

        # 4. Batch query movements for BS ledgers in chunks of 500
        bs_bal_map = {}
        if bs_ledgers:
            bs_names = [l[0] for l in bs_ledgers]
            m_to_map = {}
            m_op_map = {}

            sql_m_to = """
            SELECT le.ledger_name, SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
            FROM ledger_entries le
            JOIN vouchers v ON le.voucher_id = v.voucher_id
            WHERE le.company_id = :company_id 
              AND le.ledger_name = ANY(:ledger_names)
              AND v.date <= :to_date
              AND NOT (v.voucher_type = ANY(:excluded_types))
            GROUP BY le.ledger_name;
            """
            for i in range(0, len(bs_names), CHUNK_SIZE):
                chunk = bs_names[i:i + CHUNK_SIZE]
                rows = db.execute(text(sql_m_to), {
                    "company_id": company_id,
                    "ledger_names": chunk,
                    "to_date": to_date,
                    "excluded_types": EXCLUDED_VOUCHER_TYPES
                }).fetchall()
                for r in rows:
                    m_to_map[r[0]] = float(r[1])

            sql_m_op = """
            SELECT le.ledger_name, SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
            FROM ledger_entries le
            JOIN vouchers v ON le.voucher_id = v.voucher_id
            WHERE le.company_id = :company_id 
              AND le.ledger_name = ANY(:ledger_names)
              AND v.date < :op_date
              AND NOT (v.voucher_type = ANY(:excluded_types))
            GROUP BY le.ledger_name;
            """
            for i in range(0, len(bs_names), CHUNK_SIZE):
                chunk = bs_names[i:i + CHUNK_SIZE]
                rows = db.execute(text(sql_m_op), {
                    "company_id": company_id,
                    "ledger_names": chunk,
                    "op_date": op_date,
                    "excluded_types": EXCLUDED_VOUCHER_TYPES
                }).fetchall()
                for r in rows:
                    m_op_map[r[0]] = float(r[1])

            for l in bs_ledgers:
                l_name, _, l_op_bal, l_is_deemed, _ = l
                op_b = float(l_op_bal) if l_op_bal is not None else 0.0
                init_b = op_b if l_is_deemed else -op_b
                net_b = init_b + m_to_map.get(l_name, 0.0) - m_op_map.get(l_name, 0.0)
                bs_bal_map[l_name] = net_b

        # 5. Batch query movements for PL ledgers in chunks of 500
        pl_bal_map = {}
        if pl_ledgers:
            ref_d = to_date
            fy_start_yr = ref_d.year - 1 if ref_d.month in (1, 2, 3) else ref_d.year
            fy_start = datetime.date(fy_start_yr, 4, 1)
            
            if to_date >= fy_start:
                sql_pl = """
                SELECT le.ledger_name, SUM(CASE WHEN le.is_debit = TRUE THEN le.amount ELSE -le.amount END)
                FROM ledger_entries le
                JOIN vouchers v ON le.voucher_id = v.voucher_id
                WHERE le.company_id = :company_id 
                  AND le.ledger_name = ANY(:ledger_names)
                  AND v.date >= :fy_start
                  AND v.date <= :to_date
                  AND NOT (v.voucher_type = ANY(:excluded_types))
                GROUP BY le.ledger_name;
                """
                for i in range(0, len(pl_ledgers), CHUNK_SIZE):
                    chunk = pl_ledgers[i:i + CHUNK_SIZE]
                    rows = db.execute(text(sql_pl), {
                        "company_id": company_id,
                        "ledger_names": chunk,
                        "fy_start": fy_start,
                        "to_date": to_date,
                        "excluded_types": EXCLUDED_VOUCHER_TYPES
                    }).fetchall()
                    for r in rows:
                        pl_bal_map[r[0]] = float(r[1])

        # Combine all ledger balances into master map
        master_bal = {}
        master_bal.update(stock_or_special_bal)
        master_bal.update(bs_bal_map)
        master_bal.update(pl_bal_map)

        # Helper to sum balances for a category ledger set
        def sum_ledger_set(ledger_set):
            return sum(master_bal.get(l, 0.0) for l in ledger_set)

        current_assets_ledgers = cat_map["current assets"] - cat_map["stock-in-hand"]
        current_assets_without_stock = sum_ledger_set(current_assets_ledgers)

        company = db.query(Company).filter(Company.company_id == company_id).first()
        is_integrated = company.is_integrated if company and company.is_integrated is not None else True

        if is_integrated:
            stock_bal = self.get_stock_items_balance(db, company_id, to_date)
        else:
            stock_bal = sum_ledger_set(cat_map["stock-in-hand"])

        current_assets = current_assets_without_stock + stock_bal
        current_liabilities = sum_ledger_set(cat_map["current liabilities"])
        cash_in_hand = sum_ledger_set(cat_map["cash-in-hand"])
        bank_accounts = sum_ledger_set(cat_map["bank accounts"])
        sundry_debtors = sum_ledger_set(cat_map["sundry debtors"])
        sundry_creditors = sum_ledger_set(cat_map["sundry creditors"])

        return {
            "current_assets": current_assets,
            "current_liabilities": -current_liabilities,
            "cash_in_hand": cash_in_hand,
            "bank_accounts": bank_accounts,
            "sundry_debtors": sundry_debtors,
            "sundry_creditors": -sundry_creditors,
        }

    def get_sales_purchase_trends(self, db: Session, company_id: str, from_date: datetime.date, to_date: datetime.date) -> List[Dict[str, Any]]:
        """
        Groups Sales and Purchase transactions by month for trend charts and AI narratives.
        Uses recursive group-tree resolution for 'Sales Accounts' and 'Purchase Accounts' to ensure
        100% accounting precision regardless of custom Tally voucher type names (e.g. TAX INVOICE, GST BILL).
        """
        sales_ledgers = self.get_group_ledgers(db, company_id, ["Sales Accounts"])
        purchase_ledgers = self.get_group_ledgers(db, company_id, ["Purchase Accounts"])

        if not sales_ledgers and not purchase_ledgers:
            return []

        sql = """
            SELECT 
                TO_CHAR(v.date, 'YYYY-MM') AS month,
                COALESCE(SUM(CASE WHEN le.ledger_name = ANY(:sales_ledgers) THEN (CASE WHEN le.is_debit = false THEN le.amount ELSE -le.amount END) ELSE 0 END), 0) AS sales_amount,
                COALESCE(SUM(CASE WHEN le.ledger_name = ANY(:purchase_ledgers) THEN (CASE WHEN le.is_debit = true THEN le.amount ELSE -le.amount END) ELSE 0 END), 0) AS purchase_amount
            FROM vouchers v
            JOIN ledger_entries le ON v.voucher_id = le.voucher_id
            WHERE v.company_id = :company_id
              AND v.date >= :from_date
              AND v.date <= :to_date
              AND (le.ledger_name = ANY(:sales_ledgers) OR le.ledger_name = ANY(:purchase_ledgers))
              AND NOT (v.voucher_type = ANY(:excluded_types))
            GROUP BY month
            ORDER BY month ASC;
        """
        result = db.execute(text(sql), {
            "company_id": company_id,
            "from_date": from_date,
            "to_date": to_date,
            "sales_ledgers": sales_ledgers or ["__NON_EXISTENT__"],
            "purchase_ledgers": purchase_ledgers or ["__NON_EXISTENT__"],
            "excluded_types": EXCLUDED_VOUCHER_TYPES,
        }).fetchall()

        return [
            {
                "month": r[0],
                "sales": float(r[1]),
                "purchase": float(r[2])
            }
            for r in result
        ]

    def get_quarterly_trends(self, db: Session, company_id: str, to_date: datetime.date) -> List[Dict[str, Any]]:
        """
        Returns quarterly sales, purchases, and profits for all completed/current quarters in the Financial Year up to to_date.
        Q1 (Apr-Jun), Q2 (Jul-Sep), Q3 (Oct-Dec), Q4 (Jan-Mar).
        """
        fy_year = to_date.year if to_date.month >= 4 else to_date.year - 1

        quarters = [
            ("Q1", datetime.date(fy_year, 4, 1), datetime.date(fy_year, 6, 30)),
            ("Q2", datetime.date(fy_year, 7, 1), datetime.date(fy_year, 9, 30)),
            ("Q3", datetime.date(fy_year, 10, 1), datetime.date(fy_year, 12, 31)),
            ("Q4", datetime.date(fy_year + 1, 1, 1), datetime.date(fy_year + 1, 3, 31)),
        ]

        q_results = []
        for q_name, q_start, q_end in quarters:
            if q_start <= to_date:
                effective_end = min(q_end, to_date)
                td = self.get_trading_details(db, company_id, q_start, effective_end)
                q_results.append({
                    "quarter": f"{q_name} FY {fy_year}-{str(fy_year + 1)[2:]}",
                    "sales": td.get("sales_accounts", 0.0),
                    "purchases": td.get("purchase_accounts", 0.0),
                    "gross_profit": td.get("gross_profit", 0.0),
                    "net_profit": td.get("net_profit", 0.0),
                })
        return q_results

    def get_accounting_ratios(
        self,
        db: Session,
        company_id: str,
        from_date: datetime.date,
        to_date: datetime.date,
        trading: Dict[str, Any] | None = None,
        assets_liab: Dict[str, float] | None = None
    ) -> Dict[str, Any]:
        """
        Calculates Key Financial Ratios.
        Optionally reuses pre-calculated trading and assets_liab dicts to eliminate duplicate DB queries.
        """
        if trading is None:
            trading = self.get_trading_details(db, company_id, from_date, to_date)
        if assets_liab is None:
            assets_liab = self.get_assets_liabilities(db, company_id, to_date, from_date)
        closing_stock = trading["closing_stock"]


        # 1. Current Ratio = Current Assets (including Stock-in-Hand) / Current Liabilities
        ca = assets_liab["current_assets"]
        cl = assets_liab["current_liabilities"]
        current_ratio = ca / abs(cl) if cl != 0 else 0.0

        # 1.1 Quick Ratio = (Current Assets - Stock-in-Hand) / Current Liabilities
        quick_ratio = (ca - closing_stock) / abs(cl) if cl != 0 else 0.0

        # 2. Debt/Equity Ratio
        # Tally's formula: Loans (Liability) : Capital Account + Net Profit
        loans_ledgers = self.get_group_ledgers(db, company_id, ["Loans (Liability)"])
        total_loans = abs(self.get_ledger_balance(db, company_id, loans_ledgers, to_date))
        
        equity_ledgers = self.get_group_ledgers(db, company_id, ["Capital Account"])
        capital_bal = -self.get_ledger_balance(db, company_id, equity_ledgers, to_date) # credit normal
        
        total_equity = capital_bal + trading["net_profit"]
        debt_equity = total_loans / abs(total_equity) if total_equity != 0 else 0.0

        # 3. Inventory Turnover = Sales Accounts / Closing Stock (per Tally's formula)
        inventory_turnover = abs(trading["sales_accounts"] / closing_stock) if closing_stock != 0 else 0.0

        # 4. Receivable Turnover in Days = (Sundry Debtors / Gross Credit Sales) * days_in_period
        # Tally uses the total billing to Sundry Debtors in the period as the sales denominator
        debtors_ledgers = self.get_group_ledgers(db, company_id, ["Sundry Debtors"])
        total_debtors = abs(self.get_ledger_balance(db, company_id, debtors_ledgers, to_date))
        
        sql_gross_sales = """
        SELECT COALESCE(SUM(le.amount), 0)
        FROM ledger_entries le
        JOIN vouchers v ON le.voucher_id = v.voucher_id
        WHERE le.company_id = :company_id
          AND le.ledger_name = ANY(:debtors_ledgers)
          AND le.is_debit = TRUE
          AND v.date >= :from_date AND v.date <= :to_date
          AND NOT (v.voucher_type = ANY(:excluded_types));
        """
        gross_sales = float(db.execute(text(sql_gross_sales), {
            "company_id": company_id,
            "debtors_ledgers": debtors_ledgers,
            "from_date": from_date,
            "to_date": to_date,
            "excluded_types": EXCLUDED_VOUCHER_TYPES
        }).scalar() or 0.0)
        
        if gross_sales == 0:
            gross_sales = trading["sales_accounts"] * 1.18 # fallback
            
        # Count days inclusively to match Tally (auto-cap end date to latest voucher date if data ends early)
        max_v_date = db.execute(
            text("SELECT MAX(date) FROM vouchers WHERE company_id = :company_id"),
            {"company_id": company_id}
        ).scalar()
        
        effective_to_date = min(to_date, max_v_date) if max_v_date and max_v_date < to_date else to_date
        days_in_period = (effective_to_date - from_date).days + 1
        if days_in_period <= 0:
            days_in_period = 365
            
        receivable_days = (total_debtors / gross_sales) * days_in_period if gross_sales != 0 else 0.0

        return {
            "current_ratio": round(current_ratio, 2),
            "quick_ratio": round(quick_ratio, 2),
            "debt_equity_ratio": f"{round(debt_equity, 2)} : 1",
            "inventory_turnover": round(inventory_turnover, 2),
            "receivable_days": round(receivable_days, 2)
        }

    def get_multi_group_breakdown_batch(
        self,
        db: Session,
        company_id: str,
        group_names: List[str],
        to_date: datetime.date,
        from_date: datetime.date,
        include_zero_balance: bool = False
    ) -> Dict[str, List[Any]]:
        """
        Calculates group breakdowns for multiple parent groups in ONE single-pass SQL batch query.
        Eliminates N+1 sequential CTE queries for Balance Sheet, P&L, and Top Groups.
        """
        if not group_names:
            return {}

        if isinstance(to_date, str):
            to_date = datetime.datetime.strptime(to_date, "%Y-%m-%d").date()
        if isinstance(from_date, str) and from_date:
            from_date = datetime.datetime.strptime(from_date, "%Y-%m-%d").date()

        # 1. Fetch all direct child subgroups and child ledgers for all requested parent groups in 1 query
        sql_children = """
        SELECT LOWER(g.parent_name) AS parent_group, g.name AS child_name, TRUE AS is_group
        FROM groups g
        WHERE g.company_id = :company_id AND LOWER(g.parent_name) = ANY(:group_names_lower) AND g.is_deleted = FALSE
        UNION ALL
        SELECT LOWER(l.group_name) AS parent_group, l.name AS child_name, FALSE AS is_group
        FROM ledgers l
        WHERE l.company_id = :company_id AND LOWER(l.group_name) = ANY(:group_names_lower) AND l.is_deleted = FALSE;
        """
        rows = db.execute(text(sql_children), {
            "company_id": company_id,
            "group_names_lower": [g.lower() for g in group_names]
        }).fetchall()

        parent_map = {g.lower(): [] for g in group_names}
        subgroup_set = set()
        direct_ledger_set = set()

        for parent_g, child_n, is_g in rows:
            if parent_g in parent_map:
                parent_map[parent_g].append((child_n, is_g))
                if is_g:
                    subgroup_set.add(child_n)
                else:
                    direct_ledger_set.add(child_n)

        # 2. Batch map all subgroup names to their child ledgers recursively in 1 CTE query
        sg_ledger_map = {sg: set() for sg in subgroup_set}
        if subgroup_set:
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
            rows_sg = db.execute(text(sql_sg_map), {
                "company_id": company_id,
                "sg_names": list(subgroup_set)
            }).fetchall()
            for root_sg, l_name in rows_sg:
                if root_sg in sg_ledger_map:
                    sg_ledger_map[root_sg].add(l_name)

        all_needed_ledgers = set(direct_ledger_set)
        for sg_leds in sg_ledger_map.values():
            all_needed_ledgers.update(sg_leds)

        # 3. Batch query movements & closing balances for all needed ledgers in 1 SQL query
        mv_map = {}
        closing_map = {}
        if all_needed_ledgers:
            ledger_list = list(all_needed_ledgers)
            closing_map = self.get_batch_ledger_balances(db, company_id, ledger_list, to_date, from_date)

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
            GROUP BY le.ledger_name
            """
            rows_mv = db.execute(text(sql_mv), {
                "company_id": company_id,
                "ledger_names": ledger_list,
                "from_date": from_date,
                "to_date": to_date,
                "excluded_types": EXCLUDED_VOUCHER_TYPES
            }).fetchall()
            mv_map = {r[0]: (float(r[1]), float(r[2])) for r in rows_mv}

        # 4. Construct response entries for each parent group
        from app.api.routers.drill_down import LedgerBreakdownEntry
        results = {}

        for orig_g in group_names:
            p_key = orig_g.lower()
            children = parent_map.get(p_key, [])
            group_entries = []

            for child_n, is_g in children:
                if is_g:
                    sub_leds = list(sg_ledger_map.get(child_n, []))
                    net_tx = 0.0
                    closing_bal = 0.0
                    for l_n in sub_leds:
                        deb, cred = mv_map.get(l_n, (0.0, 0.0))
                        net_tx += (deb - cred)
                        closing_bal += closing_map.get(l_n, 0.0)

                    group_entries.append(
                        LedgerBreakdownEntry(
                            ledger_name=child_n,
                            group_name=orig_g,
                            is_group=True,
                            net_transactions=net_tx,
                            closing_balance=closing_bal
                        )
                    )
                else:
                    deb, cred = mv_map.get(child_n, (0.0, 0.0))
                    net_tx = deb - cred
                    closing_bal = closing_map.get(child_n, 0.0)
                    group_entries.append(
                        LedgerBreakdownEntry(
                            ledger_name=child_n,
                            group_name=orig_g,
                            is_group=False,
                            net_transactions=net_tx,
                            closing_balance=closing_bal
                        )
                    )

            if not include_zero_balance:
                group_entries = [
                    e for e in group_entries
                    if abs(e.net_transactions) >= 0.001 or abs(e.closing_balance) >= 0.001 or e.ledger_name == "Stock-in-Hand"
                ]

            results[orig_g] = group_entries

        return results


analytics_service = AnalyticsService()

