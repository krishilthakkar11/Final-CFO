"""
Financial Query Agent — queries the company's database using native LLM tool calling, 
deterministic date resolution, and conversational memory.
"""
import datetime
from sqlalchemy.orm import Session
from app.services.agent.state import AgentState
from app.services.agent.prompts import FINANCIAL_SYSTEM_PROMPT
from app.services.agent.date_resolver import extract_and_resolve_period, resolve_period
from app.services.llm_client import call_llm, call_llm_with_tools
from app.services.analytics_service import analytics_service


FINANCIAL_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_trading_details",
            "description": "Gets P&L data: sales, purchases, direct/indirect expenses, gross profit, net profit for a date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period_phrase": {"type": "string", "description": "Natural language period phrase."},
                    "from_date": {"type": "string", "description": "Start date YYYY-MM-DD."},
                    "to_date": {"type": "string", "description": "End date YYYY-MM-DD."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_cash_flow",
            "description": "Gets cash inflow and outflow breakdown by category for a date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period_phrase": {"type": "string"},
                    "from_date": {"type": "string"},
                    "to_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_assets_liabilities",
            "description": "Gets Balance Sheet: current assets, fixed assets, liabilities, equity as of a specific date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period_phrase": {"type": "string"},
                    "as_of_date": {"type": "string", "description": "As of date YYYY-MM-DD."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_accounting_ratios",
            "description": "Gets key financial ratios: current ratio, quick ratio, debt-equity, receivable days, payable days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period_phrase": {"type": "string"},
                    "from_date": {"type": "string"},
                    "to_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_sales_purchase_trends",
            "description": "Gets monthly sales and purchase trend comparison data.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period_phrase": {"type": "string"},
                    "from_date": {"type": "string"},
                    "to_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_group_breakdown",
            "description": "Gets ledger-wise breakdown for a specific accounting group (e.g. 'Sundry Debtors', 'Sundry Creditors', 'Indirect Expenses', 'Direct Expenses', 'Bank Accounts').",
            "parameters": {
                "type": "object",
                "properties": {
                    "group_name": {
                        "type": "string",
                        "description": "Tally group name such as 'Sundry Debtors', 'Sundry Creditors', 'Indirect Expenses', 'Direct Expenses', 'Sales Accounts', 'Purchase Accounts', 'Bank Accounts', 'Cash-in-Hand'."
                    },
                    "period_phrase": {"type": "string"},
                    "from_date": {"type": "string"},
                    "to_date": {"type": "string"},
                },
                "required": ["group_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_quarterly_trends",
            "description": "Gets quarter-over-quarter trend comparison across the Indian Financial Year.",
            "parameters": {
                "type": "object",
                "properties": {
                    "as_of_date": {"type": "string"},
                },
                "required": [],
            },
        },
    },
]


def financial_agent(state: AgentState) -> dict:
    from app.core.db import SessionLocal
    db = SessionLocal()
    
    try:
        company_id = state.get("company_id")
        if not company_id:
            return {
                "ai_response": "To view financial data, ledger balances, P&L numbers, or accounting ratios, please select a company from the dropdown menu in the top header. You are currently in **General Mode**.",
                "metadata": {"general_mode_prompt": True}
            }
        today = datetime.date.today()
        
        # 1. Resolve date range: Check current prompt first, then check recent chat history
        global_dates = extract_and_resolve_period(state["prompt"], today)
        if not global_dates and state.get("chat_history"):
            # Scan backwards for the most recently referenced financial period
            for msg in reversed(state["chat_history"]):
                if msg.get("role") == "user":
                    candidate = extract_and_resolve_period(msg.get("content", ""), today)
                    if candidate:
                        global_dates = candidate
                        break
        
        if not global_dates:
            # Default to last complete month
            first_of_current = today.replace(day=1)
            last_of_prev = first_of_current - datetime.timedelta(days=1)
            first_of_prev = last_of_prev.replace(day=1)
            global_dates = (first_of_prev, last_of_prev)
            
        global_from_date, global_to_date = global_dates
        
        # Build chat history summary for context
        history_summary = ""
        if state.get("chat_history"):
            recent_msgs = state["chat_history"][-4:]
            h_lines = []
            for m in recent_msgs:
                role = "User" if m.get("role") == "user" else "Assistant"
                h_lines.append(f"{role}: {m.get('content', '')[:300]}")
            history_summary = "Previous Conversation Context:\n" + "\n".join(h_lines) + "\n\n"
        
        # Phase 1: Tool call planning using LLM
        tool_prompt = (
            f"Today's date is {today.isoformat()}. Indian Financial Year runs April 1 to March 31.\n"
            f"Target Financial Period: {global_from_date.isoformat()} to {global_to_date.isoformat()}.\n\n"
            f"{history_summary}"
            f"User Question: {state['prompt']}\n\n"
            f"RULES FOR TOOL SELECTION:\n"
            f"1. If the previous conversation was a COMPARISON (e.g. Q2 vs Q3, or period vs period) and the user says 'more detailed', 'why?', or 'elaborate', MAINTAIN the exact comparative focus. Call 'get_quarterly_trends' or group breakdown tools for those specific periods rather than reverting to a generic full-year overview.\n"
            f"2. Call all relevant data tools needed to answer the user's specific inquiry thoroughly.\n"
            f"3. If the message is purely conversational (greetings, thanks), respond in text without calling tools."
        )
        
        tool_response = call_llm_with_tools(
            system_prompt=FINANCIAL_SYSTEM_PROMPT,
            user_prompt=tool_prompt,
            tools=FINANCIAL_TOOLS,
        )
        
        tool_calls = tool_response.get("tool_calls", [])
        if not tool_calls:
            return {
                **state,
                "ai_response": tool_response.get("text", "How can I assist you with your financial data today?"),
                "metadata": {
                    "model_name": tool_response.get("model_name"),
                    "token_count": tool_response.get("token_count"),
                    "duration_ms": tool_response.get("duration_ms"),
                }
            }
        
        # Phase 2: Execute data retrieval functions preserving raw values & distinct period tags
        import json
        from app.services.report_prompts import _preformat_data

        executed_results = []
        raw_results_by_period = {}  # (from_date, to_date) -> {tool_name: data}

        for tc in tool_calls:
            tool_name = tc.get("name")
            args = tc.get("arguments", {})
            
            # Check if this specific tool call has an explicit override period, else use global_dates
            specific_dates = _resolve_tool_dates(args, today)
            from_date, to_date = specific_dates if specific_dates else (global_from_date, global_to_date)
            
            data = _execute_tool(db, company_id, tool_name, args, from_date, to_date)
            
            period_key = (from_date, to_date)
            if period_key not in raw_results_by_period:
                raw_results_by_period[period_key] = {}
            raw_results_by_period[period_key][tool_name] = data

            executed_results.append({
                "tool": tool_name,
                "from_date": from_date.strftime('%d-%b-%Y'),
                "to_date": to_date.strftime('%d-%b-%Y'),
                "data": _preformat_data(data)
            })
        
        # Check if we have multiple periods for side-by-side comparison tables
        prebuilt_comparison_tables = ""
        if len(raw_results_by_period) >= 2:
            sorted_periods = sorted(raw_results_by_period.keys(), key=lambda p: (p[0], p[1]))
            p1, p2 = sorted_periods[0], sorted_periods[1]
            prebuilt_comparison_tables = _build_deterministic_comparison_tables(
                p1, p2, raw_results_by_period[p1], raw_results_by_period[p2]
            )

        # Format distinct period data blocks for LLM context
        data_blocks = []
        for item in executed_results:
            data_blocks.append(
                f"### {item['tool']} [{item['from_date']} to {item['to_date']}]:\n"
                f"{json.dumps(item['data'], indent=2, default=str)}"
            )
        formatted_data = "\n\n".join(data_blocks)
        
        if prebuilt_comparison_tables:
            format_prompt = (
                f"Financial Comparison: {global_from_date.strftime('%d-%b-%Y')} to {global_to_date.strftime('%d-%b-%Y')}\n\n"
                f"{history_summary}"
                f"Current User Request: {state['prompt']}\n\n"
                f"════════════════════════════════════════════════════════════════════════\n"
                f"PRE-COMPUTED DETERMINISTIC FINANCIAL TABLES (MATHEMATICALLY EXACT):\n"
                f"════════════════════════════════════════════════════════════════════════\n"
                f"{prebuilt_comparison_tables}\n\n"
                f"════════════════════════════════════════════════════════════════════════\n"
                f"RAW BACKEND DATA FOR REFERENCE:\n"
                f"════════════════════════════════════════════════════════════════════════\n"
                f"{formatted_data}\n\n"
                f"STRICT REPORTING & PLAIN LANGUAGE INSTRUCTIONS:\n"
                f"1. MANDATORY VERBATIM TABLE USAGE: You MUST COPY ALL 5 PRE-COMPUTED TABLES EXACTLY into your report under their respective section headers. DO NOT skip or omit any row (specifically Opening Stock, Closing Stock, Cash in Hand, Bank Accounts, Sundry Debtors, and Sundry Creditors must be fully preserved with their exact % Change values).\n"
                f"2. REPORT STRUCTURE: Structure the comparative report with the following clean sections:\n"
                f"   - ## Executive Summary\n"
                f"   - ## 1. Trading Performance Comparison (Insert Table 1 containing Sales, Purchases, Direct Expenses, Opening Stock, Closing Stock, Gross Profit, Indirect Expenses, Indirect Incomes, Net Profit, followed by Observations in plain English)\n"
                f"   - ## 2. Profitability Analysis (Insert Table 2, followed by Margin Insights in plain English)\n"
                f"   - ## 3. Cash Flow Analysis (Insert Table 3, followed by Cash Flow Insights in plain English)\n"
                f"   - ## 4. Working Capital & Liquidity Analysis (Insert Table 4 containing Current Assets, Current Liabilities, Working Capital, Cash in Hand, Bank Accounts, Sundry Debtors, Sundry Creditors, followed by plain English explanation of Debtors & Creditors)\n"
                f"   - ## 5. Accounting Ratios & Efficiency Metrics (Insert Table 5, followed by Plain English efficiency summary)\n"
                f"   - ## 6. Strategic Takeaways (Subsections: Strengths, Areas of Concern, Recommendations)\n"
                f"3. PLAIN, SIMPLE ENGLISH RULES (STRICT):\n"
                f"   - Write all narrative sections in simple, everyday English as if explaining to a smart shop owner who never studied finance.\n"
                f"   - AVOID financial jargon and business-speak. Do NOT use words like 'operational leverage', 'capital structure', 'procurement timing misalignment', 'demand-driven', 'corroborated by', or 'liquidity compression'.\n"
                f"   - If a financial term must be used (e.g., 'Gross Margin', 'Sundry Debtors'), briefly explain it in plain words the first time it appears (e.g. 'Sundry Debtors (money customers owe the company)').\n"
                f"   - Avoid stacked clauses and semicolons. Break long sentences into two short ones.\n"
                f"   - Numbers and tables stay exactly as provided — only the surrounding sentences should be simplified.\n"
                f"   - Example of what NOT to do: 'Operating leverage demonstrates improved cost discipline, partially offsetting purchase cost inflation.'\n"
                f"   - Example of what TO do: 'The company spent less on overheads this year. This helped balance out the higher cost of purchases.'\n"
                f"4. ACCURATE COMMENTARY: When discussing numbers in the text commentary, quote the exact figures and % changes from the pre-computed tables above."
            )
        else:
            format_prompt = (
                f"Financial Period: {global_from_date.strftime('%d-%b-%Y')} to {global_to_date.strftime('%d-%b-%Y')}\n\n"
                f"{history_summary}"
                f"Current User Request: {state['prompt']}\n\n"
                f"Actual Financial Data Retrieved from Database:\n\n"
                f"{formatted_data}\n\n"
                f"Instructions:\n"
                f"- Using the retrieved financial data, address the user's request thoroughly.\n"
                f"- Write in simple, everyday conversational English for a business owner — avoid complex accounting jargon.\n"
                f"- If using a financial term (e.g., Gross Profit, Sundry Debtors), briefly clarify what it means in plain words.\n"
                f"- Keep sentences short and clear.\n"
                f"- Format all monetary amounts in ₹ with Lakh/Crore notation.\n"
                f"- Ensure all numbers match the database output exactly."
            )
        
        response = call_llm(
            system_prompt=FINANCIAL_SYSTEM_PROMPT,
            user_prompt=format_prompt,
            max_tokens=4000
        )
        
        return {
            **state,
            "ai_response": response.get("text", ""),
            "metadata": {
                "tools_called": [tc["name"] for tc in tool_calls],
                "period_from": global_from_date.isoformat(),
                "period_to": global_to_date.isoformat(),
                "model_name": response.get("model_name"),
                "token_count": response.get("token_count"),
                "input_tokens": response.get("input_tokens", 0),
                "output_tokens": response.get("output_tokens", 0),
                "cost_usd": response.get("cost_usd", 0.0),
                "duration_ms": response.get("duration_ms"),
            }
        }
    except Exception as e:
        return {
            **state,
            "ai_response": f"❌ An error occurred while retrieving financial data: {str(e)}"
        }
    finally:
        db.close()


def _resolve_tool_dates(args: dict, today: datetime.date) -> tuple[datetime.date, datetime.date] | None:
    if not isinstance(args, dict):
        return None
        
    period_phrase = args.get("period_phrase", "").strip() if isinstance(args.get("period_phrase"), str) else ""
    if period_phrase:
        resolved = resolve_period(period_phrase, today)
        if resolved:
            return resolved
    
    from_str = args.get("from_date")
    to_str = args.get("to_date") or args.get("as_of_date")
    
    if from_str and to_str:
        try:
            from_date = datetime.datetime.strptime(from_str, "%Y-%m-%d").date()
            to_date = datetime.datetime.strptime(to_str, "%Y-%m-%d").date()
            return (from_date, to_date)
        except ValueError:
            pass
    elif to_str:
        try:
            to_date = datetime.datetime.strptime(to_str, "%Y-%m-%d").date()
            return (to_date, to_date)
        except ValueError:
            pass
            
    return None


def _execute_tool(db: Session, company_id: str, tool_name: str, args: dict,
                  from_date: datetime.date, to_date: datetime.date) -> dict:
    try:
        if tool_name == "get_trading_details":
            return analytics_service.get_trading_details(db, company_id, from_date, to_date)
        elif tool_name == "get_cash_flow":
            return analytics_service.get_cash_flow(db, company_id, from_date, to_date)
        elif tool_name == "get_assets_liabilities":
            return analytics_service.get_assets_liabilities(db, company_id, to_date, from_date)
        elif tool_name == "get_accounting_ratios":
            return analytics_service.get_accounting_ratios(db, company_id, from_date, to_date)
        elif tool_name == "get_sales_purchase_trends":
            return analytics_service.get_sales_purchase_trends(db, company_id, from_date, to_date)
        elif tool_name == "get_group_breakdown":
            group_name = args.get("group_name", "") if isinstance(args, dict) else ""
            ledger_names = analytics_service.get_group_ledgers(db, company_id, [group_name]) if group_name else []
            balances = analytics_service.get_batch_ledger_balances(db, company_id, ledger_names, to_date, from_date) if ledger_names else {}
            return {"group": group_name, "ledgers": balances}
        elif tool_name == "get_quarterly_trends":
            return analytics_service.get_quarterly_trends(db, company_id, to_date)
        else:
            return {"error": f"Unknown tool: {tool_name}"}
    except Exception as e:
        return {"error": str(e)}


def calculate_pct_change(old_value: float | int | None, new_value: float | int | None) -> str:
    """Returns a formatted % change string with 1-decimal precision. Handles zero/near-zero base safely."""
    if old_value is None or new_value is None:
        return "—"
    try:
        old_v = float(old_value)
        new_v = float(new_value)
    except (ValueError, TypeError):
        return "—"
    if abs(old_v) < 1e-6:
        if abs(new_v) < 1e-6:
            return "0.0%"
        return "New"
    pct = ((new_v - old_v) / abs(old_v)) * 100
    sign = "+" if pct > 0 else ""
    return f"{sign}{pct:.1f}%"


def format_currency_indian(val: float | int | None) -> str:
    if val is None:
        return "—"
    if not isinstance(val, (int, float)) or isinstance(val, bool):
        return str(val)
    abs_v = abs(val)
    sign = "-" if val < 0 else ""
    if abs_v >= 10_000_000:
        return f"{sign}₹{abs_v / 10_000_000:.2f} Cr"
    elif abs_v >= 100_000:
        return f"{sign}₹{abs_v / 100_000:.2f} L"
    elif abs_v >= 1_000:
        return f"{sign}₹{abs_v / 1_000:.1f} K"
    else:
        return f"{sign}₹{abs_v:,.2f}"


def format_diff_inr(old_val: float | int | None, new_val: float | int | None) -> str:
    if old_val is None or new_val is None:
        return "—"
    try:
        diff = float(new_val) - float(old_val)
    except (ValueError, TypeError):
        return "—"
    sign = "+" if diff > 0 else ("-" if diff < 0 else "")
    abs_d = abs(diff)
    if abs_d >= 10_000_000:
        return f"{sign}₹{abs_d / 10_000_000:.2f} Cr"
    elif abs_d >= 100_000:
        return f"{sign}₹{abs_d / 100_000:.2f} L"
    elif abs_d >= 1_000:
        return f"{sign}₹{abs_d / 1_000:.1f} K"
    else:
        return f"{sign}₹{abs_d:,.2f}"


def _get_period_label(from_d: datetime.date, to_d: datetime.date) -> str:
    if from_d.month == 4 and from_d.day == 1 and to_d.month == 3 and to_d.day == 31 and to_d.year == from_d.year + 1:
        y1 = str(from_d.year)[-2:]
        y2 = str(to_d.year)[-2:]
        return f"FY {y1}-{y2}"
    return f"{from_d.strftime('%b %Y')} to {to_d.strftime('%b %Y')}"


def _build_deterministic_comparison_tables(
    p1: tuple[datetime.date, datetime.date],
    p2: tuple[datetime.date, datetime.date],
    data1: dict,
    data2: dict
) -> str:
    p1_label = _get_period_label(p1[0], p1[1])
    p2_label = _get_period_label(p2[0], p2[1])

    tables = []

    # 1. Trading Performance Comparison
    t1 = data1.get("get_trading_details", {})
    t2 = data2.get("get_trading_details", {})
    if isinstance(t1, dict) and isinstance(t2, dict) and "sales_accounts" in t1 and "sales_accounts" in t2:
        trading_rows = [
            ("Sales", t1.get("sales_accounts", 0.0), t2.get("sales_accounts", 0.0)),
            ("Purchases", t1.get("purchase_accounts", 0.0), t2.get("purchase_accounts", 0.0)),
            ("Direct Expenses", t1.get("direct_expenses", 0.0), t2.get("direct_expenses", 0.0)),
            ("Opening Stock", t1.get("opening_stock", 0.0), t2.get("opening_stock", 0.0)),
            ("Closing Stock", t1.get("closing_stock", 0.0), t2.get("closing_stock", 0.0)),
            ("Gross Profit", t1.get("gross_profit", 0.0), t2.get("gross_profit", 0.0)),
            ("Indirect Expenses", t1.get("indirect_expenses", 0.0), t2.get("indirect_expenses", 0.0)),
            ("Indirect Incomes", t1.get("indirect_incomes", 0.0), t2.get("indirect_incomes", 0.0)),
            ("Net Profit", t1.get("net_profit", 0.0), t2.get("net_profit", 0.0)),
        ]
        t_lines = [
            "### 1. Trading Performance Comparison",
            f"| Metric | {p1_label} | {p2_label} | Absolute Change | % Change |",
            "|---|---|---|---|---|",
        ]
        for name, v1, v2 in trading_rows:
            t_lines.append(
                f"| **{name}** | {format_currency_indian(v1)} | {format_currency_indian(v2)} | {format_diff_inr(v1, v2)} | **{calculate_pct_change(v1, v2)}** |"
            )
        tables.append("\n".join(t_lines))

        # 2. Profitability Margins
        s1 = float(t1.get("sales_accounts") or 0.0)
        s2 = float(t2.get("sales_accounts") or 0.0)
        gp1 = float(t1.get("gross_profit") or 0.0)
        gp2 = float(t2.get("gross_profit") or 0.0)
        np1 = float(t1.get("net_profit") or 0.0)
        np2 = float(t2.get("net_profit") or 0.0)

        gpm1 = (gp1 / s1 * 100) if s1 != 0 else 0.0
        gpm2 = (gp2 / s2 * 100) if s2 != 0 else 0.0
        npm1 = (np1 / s1 * 100) if s1 != 0 else 0.0
        npm2 = (np2 / s2 * 100) if s2 != 0 else 0.0

        p_lines = [
            "### 2. Profitability Analysis",
            f"| Metric | {p1_label} | {p2_label} | Change |",
            "|---|---|---|---|",
            f"| **Gross Profit Margin** | {gpm1:.1f}% | {gpm2:.1f}% | **{gpm2 - gpm1:+.2f} pp** |",
            f"| **Net Profit Margin** | {npm1:.2f}% | {npm2:.2f}% | **{npm2 - npm1:+.2f} pp** |",
        ]
        tables.append("\n".join(p_lines))

    # 3. Cash Flow Analysis
    c1 = data1.get("get_cash_flow", {})
    c2 = data2.get("get_cash_flow", {})
    if isinstance(c1, dict) and isinstance(c2, dict) and "inflow" in c1 and "inflow" in c2:
        cash_rows = [
            ("Cash Inflow", c1.get("inflow", 0.0), c2.get("inflow", 0.0)),
            ("Cash Outflow", c1.get("outflow", 0.0), c2.get("outflow", 0.0)),
            ("Net Cash Flow", c1.get("net_flow", 0.0), c2.get("net_flow", 0.0)),
        ]
        cf_lines = [
            "### 3. Cash Flow Analysis",
            f"| Metric | {p1_label} | {p2_label} | Absolute Change | % Change |",
            "|---|---|---|---|---|",
        ]
        for name, v1, v2 in cash_rows:
            cf_lines.append(
                f"| **{name}** | {format_currency_indian(v1)} | {format_currency_indian(v2)} | {format_diff_inr(v1, v2)} | **{calculate_pct_change(v1, v2)}** |"
            )
        tables.append("\n".join(cf_lines))

    # 4. Working Capital & Balance Sheet
    a1 = data1.get("get_assets_liabilities", {})
    a2 = data2.get("get_assets_liabilities", {})
    if isinstance(a1, dict) and isinstance(a2, dict) and "current_assets" in a1 and "current_assets" in a2:
        ca1 = float(a1.get("current_assets") or 0.0)
        ca2 = float(a2.get("current_assets") or 0.0)
        cl1 = float(a1.get("current_liabilities") or 0.0)
        cl2 = float(a2.get("current_liabilities") or 0.0)
        wc1 = ca1 - abs(cl1)
        wc2 = ca2 - abs(cl2)

        wc_rows = [
            ("Current Assets", ca1, ca2),
            ("Current Liabilities", abs(cl1), abs(cl2)),
            ("Working Capital", wc1, wc2),
            ("Cash in Hand", a1.get("cash_in_hand", 0.0), a2.get("cash_in_hand", 0.0)),
            ("Bank Accounts", a1.get("bank_accounts", 0.0), a2.get("bank_accounts", 0.0)),
            ("Sundry Debtors", a1.get("sundry_debtors", 0.0), a2.get("sundry_debtors", 0.0)),
            ("Sundry Creditors", a1.get("sundry_creditors", 0.0), a2.get("sundry_creditors", 0.0)),
        ]
        wc_lines = [
            "### 4. Working Capital & Liquidity Analysis",
            f"| Metric | {p1_label} | {p2_label} | Absolute Change | % Change |",
            "|---|---|---|---|---|",
        ]
        for name, v1, v2 in wc_rows:
            wc_lines.append(
                f"| **{name}** | {format_currency_indian(v1)} | {format_currency_indian(v2)} | {format_diff_inr(v1, v2)} | **{calculate_pct_change(v1, v2)}** |"
            )
        tables.append("\n".join(wc_lines))

    # 5. Accounting Ratios & Efficiency Metrics
    r1 = data1.get("get_accounting_ratios", {})
    r2 = data2.get("get_accounting_ratios", {})
    if isinstance(r1, dict) and isinstance(r2, dict) and "current_ratio" in r1 and "current_ratio" in r2:
        cr1 = float(r1.get("current_ratio") or 0.0)
        cr2 = float(r2.get("current_ratio") or 0.0)
        qr1 = float(r1.get("quick_ratio") or 0.0)
        qr2 = float(r2.get("quick_ratio") or 0.0)
        it1 = float(r1.get("inventory_turnover") or 0.0)
        it2 = float(r2.get("inventory_turnover") or 0.0)
        rd1 = float(r1.get("receivable_days") or 0.0)
        rd2 = float(r2.get("receivable_days") or 0.0)
        de1 = str(r1.get("debt_equity_ratio") or "—")
        de2 = str(r2.get("debt_equity_ratio") or "—")

        ratio_lines = [
            "### 5. Accounting Ratios & Efficiency Metrics",
            f"| Ratio | {p1_label} | {p2_label} | Variance | Assessment |",
            "|---|---|---|---|---|",
            f"| **Current Ratio** | {cr1:.2f} | {cr2:.2f} | {cr2 - cr1:+.2f} | {'Healthy liquidity position' if cr2 >= 1.5 else 'Liquidity under pressure'} |",
            f"| **Quick Ratio** | {qr1:.2f} | {qr2:.2f} | {qr2 - qr1:+.2f} | {'Adequate immediate liquidity' if qr2 >= 1.0 else 'Tight liquid reserves'} |",
            f"| **Debt-to-Equity** | {de1} | {de2} | — | {'Deleveraged capital structure' if '0.' in de2 or '1.' in de2 else 'Leverage monitor'} |",
            f"| **Inventory Turnover** | {it1:.2f}x | {it2:.2f}x | {it2 - it1:+.2f}x | {'Slower inventory movement' if it2 < it1 else 'Improved stock velocity'} |",
            f"| **Receivable Days** | {rd1:.2f} days | {rd2:.2f} days | {rd2 - rd1:+.2f} days | {'Collection cycle extended' if rd2 > rd1 else 'Faster cash recovery'} |",
        ]
        tables.append("\n".join(ratio_lines))

    return "\n\n".join(tables)
