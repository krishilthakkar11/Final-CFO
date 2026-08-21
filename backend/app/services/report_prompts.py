import json
from typing import Any

PROMPT_VERSION = "v1.0"


def _format_currency_inr(val: Any) -> str:
    """Pre-formats numeric monetary values into explicit Indian Crore / Lakhs / K text strings."""
    if not isinstance(val, (int, float)) or isinstance(val, bool):
        return val
    abs_v = abs(val)
    sign = "-" if val < 0 else ""

    if abs_v >= 10_000_000:
        return f"{sign}Rs. {abs_v / 10_000_000:.2f} Crore"
    elif abs_v >= 100_000:
        return f"{sign}Rs. {abs_v / 100_000:.2f} Lakhs"
    elif abs_v >= 1_000:
        return f"{sign}Rs. {abs_v / 1_000:.1f}K"
    else:
        return f"{sign}Rs. {abs_v:,.2f}"


def _preformat_data(obj: Any) -> Any:
    """Recursively converts all numeric monetary values in financial dictionaries to pre-formatted currency strings."""
    if isinstance(obj, dict):
        new_d = {}
        for k, v in obj.items():
            k_lower = str(k).lower()
            # Keep percentages, ratios, days, counts numeric
            if any(term in k_lower for term in ("ratio", "margin", "percent", "pct", "days", "turnover", "count", "version", "id", "debit", "credit")) and not ("amount" in k_lower or "sales" in k_lower or "purchase" in k_lower or "profit" in k_lower or "loss" in k_lower or "expense" in k_lower or "income" in k_lower):
                new_d[k] = v
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                new_d[k] = _format_currency_inr(v)
            else:
                new_d[k] = _preformat_data(v)
        return new_d
    elif isinstance(obj, list):
        return [_preformat_data(item) for item in obj]
    return obj


def _format_dict_for_prompt(data: dict) -> str:
    """Safely format pre-formatted dictionary data as clean JSON text for LLM context."""
    if not data:
        return "No data available."
    try:
        formatted_obj = _preformat_data(data)
        return json.dumps(formatted_obj, indent=2, default=str)
    except Exception:
        return str(data)


def get_prompt(report_type: str, current_data: dict, previous_data: dict, period_label: str, prev_period_label: str, is_first_year_baseline: bool = False) -> tuple[str, str]:
    """
    Returns (system_prompt, user_prompt) tuple for the specified report_type.
    """
    if report_type == "monthly_health":
        return _monthly_health_prompt(current_data, previous_data, period_label, prev_period_label, is_first_year_baseline)
    elif report_type == "expense_analysis":
        return _expense_analysis_prompt(current_data, previous_data, period_label, prev_period_label, is_first_year_baseline)
    elif report_type == "revenue_analysis":
        return _revenue_analysis_prompt(current_data, previous_data, period_label, prev_period_label, is_first_year_baseline)
    elif report_type == "working_capital":
        return _working_capital_prompt(current_data, previous_data, period_label, prev_period_label, is_first_year_baseline)
    elif report_type == "board_summary":
        return _board_summary_prompt(current_data, previous_data, period_label, prev_period_label, is_first_year_baseline)
    else:
        raise ValueError(f"Unknown report type for LLM prompt: {report_type}")


BASELINE_INSTRUCTION = (
    "\n\nCRITICAL CONTEXT — FIRST PERIOD / STANDALONE BASELINE:\n"
    "The company has NO historical records for the previous comparison period (previous period data = Rs. 0).\n"
    "1. Treat this report as a STANDALONE OPERATIONAL BASELINE review for the current period.\n"
    "2. Do NOT calculate percentage growth rates against 0 (e.g. do NOT output +Infinity% or +0% against zero baseline).\n"
    "3. Do NOT describe the business as 'waking up from dormancy', 'rebounding from zero', or 'dormant state'.\n"
    "4. Analyze current period margins, account breakdowns, customer concentration risk, and working capital cycles on their own merits."
)


SIMPLE_LANGUAGE_INSTRUCTION = (
    "\nUNIVERSAL LANGUAGE & SIMPLICITY MANDATE — SCALABLE FOR ALL SENTENCES:\n"
    "1. TARGET COMPREHENSION LEVEL: Write at a 6th-grade / 12-year-old reading level. Any non-accountant business owner must understand every sentence instantly without dictionary lookups.\n"
    "2. UNIVERSAL JARGON BAN: If a word is taught in an accounting degree or MBA textbook (e.g. DSO, aging, turnover compression, liquidity ratio, liability, accrual, margin compression), you MUST rewrite it in plain everyday English.\n"
    "3. SHOPKEEPER MENTAL MODEL: Explain every financial number like a local shopkeeper talking to a friend over tea (e.g. money coming in, money going out, goods sitting on shelves, cash left in pocket, money stuck with buyers).\n"
    "4. SHORT & DIRECT SENTENCES: Limit sentences to a maximum of 15 words. Never use long academic or multi-clause sentences. Explain what the numbers MEAN for the business owner's pocket and peace of mind.\n"
)


def _monthly_health_prompt(current_data: dict, previous_data: dict, period_label: str, prev_period_label: str, is_first_year_baseline: bool = False) -> tuple[str, str]:
    system_prompt = (
        "You are a virtual CFO writing a financial health review for an Indian SME business owner. "
        "The owner understands business, but NOT accounting jargon.\n\n"
        "RULES:\n"
        "1. Start with the SINGLE most important finding (good or bad) in the Key Highlight section.\n"
        "2. Use simple, clear language: say 'money stuck with customers' instead of 'receivables aging'.\n"
        "3. Format all currency numbers using ₹ with Lakh/Crore notation (e.g. ₹12.5L for 12.5 Lakhs, ₹1.2Cr for 1.2 Crore).\n"
        "4. Compare current period vs previous period with percentage changes where applicable.\n"
        "5. Provide 3-5 specific, actionable recommendations the owner can execute THIS WEEK.\n"
        "6. Flag urgent risks with ⚠️.\n"
        "7. Keep total response under 800 words.\n"
        "8. Do NOT just restate numbers — explain what they MEAN for business survival and growth.\n\n"
        "OUTPUT FORMAT (use these exact Markdown section headers):\n"
        "## Key Highlight\n\n"
        "## Financial Snapshot\n\n"
        "## What Changed vs Last Period\n\n"
        "## Risks & Concerns\n\n"
        "## Recommendations\n"
    )
    system_prompt += SIMPLE_LANGUAGE_INSTRUCTION
    if is_first_year_baseline:
        system_prompt += BASELINE_INSTRUCTION

    user_prompt = (
        f"Period: {period_label}\n"
        f"Previous Comparison Period: {prev_period_label}\n\n"
        f"--- CURRENT PERIOD FINANCIAL DATA ({period_label}) ---\n"
        f"{_format_dict_for_prompt(current_data)}\n\n"
        f"--- PREVIOUS PERIOD FINANCIAL DATA ({prev_period_label}) ---\n"
        f"{_format_dict_for_prompt(previous_data)}\n"
    )

    return system_prompt, user_prompt


def _expense_analysis_prompt(current_data: dict, previous_data: dict, period_label: str, prev_period_label: str, is_first_year_baseline: bool = False) -> tuple[str, str]:
    system_prompt = (
        "You are a cost auditor analyzing expenses for an Indian SME.\n"
        "Your goal is to find waste, flag unusual cost spikes, and suggest concrete expense optimizations.\n\n"
        "RULES:\n"
        "1. Rank major expense categories by size (largest first).\n"
        "2. Flag any expense item that grew significantly (>15%) compared to the previous period.\n"
        "3. Distinguish between essential operational expenses (rent, salaries) vs discretionary expenses (travel, entertainment).\n"
        "4. Format currency using ₹ with Lakh/Crore notation (₹45K, ₹12.5L).\n"
        "5. Focus ONLY on expenses. Do NOT analyze sales, revenue, or cash flow.\n"
        "6. Keep total response under 600 words.\n"
        "7. CRITICAL: Under '## Expense Overview', you MUST state the exact total expenses from 'total_expenses' provided in the data (e.g. Total Expenses (June 2026): ₹12.22L). Do NOT calculate, sum, or modify total_expenses yourself.\n\n"
        "OUTPUT FORMAT (use these exact Markdown headers):\n"
        "## Expense Overview\n\n"
        "## Top Expense Categories\n\n"
        "## Red Flags & Spikes\n\n"
        "## Cost Reduction Opportunities\n"
    )
    system_prompt += SIMPLE_LANGUAGE_INSTRUCTION
    if is_first_year_baseline:
        system_prompt += BASELINE_INSTRUCTION

    user_prompt = (
        f"Period: {period_label}\n"
        f"Previous Comparison Period: {prev_period_label}\n\n"
        f"--- CURRENT PERIOD EXPENSE DATA ({period_label}) ---\n"
        f"{_format_dict_for_prompt(current_data)}\n\n"
        f"--- PREVIOUS PERIOD EXPENSE DATA ({prev_period_label}) ---\n"
        f"{_format_dict_for_prompt(previous_data)}\n"
    )

    return system_prompt, user_prompt


def _revenue_analysis_prompt(current_data: dict, previous_data: dict, period_label: str, prev_period_label: str, is_first_year_baseline: bool = False) -> tuple[str, str]:
    system_prompt = (
        "You are a sales strategist analyzing revenue streams for an Indian SME.\n"
        "Focus on revenue quality, customer concentration risk, and growth trajectory.\n\n"
        "RULES:\n"
        "1. Identify customer or sales category concentration risk (e.g. if top accounts generate >40% of revenue).\n"
        "2. Analyze revenue trajectory (growing, flat, declining, or seasonal).\n"
        "3. Calculate overall growth rate vs previous period.\n"
        "4. Do NOT analyze expense line items or cash flow. Focus ONLY on revenue and sales margins.\n"
        "5. Format currency using ₹ with Lakh/Crore notation.\n"
        "6. Keep total response under 600 words.\n"
        "7. CRITICAL: Use official Indian Financial Year Quarter names as provided in the period label (e.g. Q4 FY 2025-26 vs Q3 FY 2025-26). Do NOT use calendar quarters.\n"
        "8. CRITICAL: All sales figures in 'sales_and_income' are POSITIVE sales revenues. Do NOT describe sales figures as returns, credits, or negative adjustments.\n"
        "9. CRITICAL: Under '## Revenue Overview', state exact total sales revenue from 'total_sales_revenue' provided in the data.\n"
        "10. QUARTERLY PROGRESSION: Under '## Trend & Trajectory Analysis', if 'quarterly_trends' is provided in the data, summarize the full Financial Year quarterly progression (e.g. Q1 -> Q2 -> Q3 -> Q4) to explain the year-long sales journey.\n\n"
        "OUTPUT FORMAT (use these exact Markdown headers):\n"
        "## Revenue Overview\n\n"
        "## Revenue & Account Breakdown\n\n"
        "## Trend & Trajectory Analysis\n\n"
        "## Growth Opportunities & Risks\n"
    )
    system_prompt += SIMPLE_LANGUAGE_INSTRUCTION
    if is_first_year_baseline:
        system_prompt += BASELINE_INSTRUCTION

    user_prompt = (
        f"Period: {period_label}\n"
        f"Previous Comparison Period: {prev_period_label}\n\n"
        f"--- CURRENT PERIOD REVENUE DATA ({period_label}) ---\n"
        f"{_format_dict_for_prompt(current_data)}\n\n"
        f"--- PREVIOUS PERIOD REVENUE DATA ({prev_period_label}) ---\n"
        f"{_format_dict_for_prompt(previous_data)}\n"
    )

    return system_prompt, user_prompt


def _working_capital_prompt(current_data: dict, previous_data: dict, period_label: str, prev_period_label: str, is_first_year_baseline: bool = False) -> tuple[str, str]:
    system_prompt = (
        "You are a treasury manager analyzing working capital and liquidity for an Indian SME.\n"
        "Your primary job is to explain the gap between reported profits and actual cash in hand.\n\n"
        "RULES:\n"
        "1. Explain why profit on paper doesn't equal cash in the bank for this business.\n"
        "2. Quantify where capital is locked up: Sundry Debtors, Inventory, or Creditor advances.\n"
        "3. Evaluate short-term debt servicing capability using Current Ratio and Quick Ratio.\n"
        "4. Format currency using ₹ with Lakh/Crore notation.\n"
        "5. Keep total response under 600 words.\n\n"
        "OUTPUT FORMAT (use these exact Markdown headers):\n"
        "## Cash & Liquidity Position\n\n"
        "## Capital Lockup Breakdown\n\n"
        "## Short-term Debt & Solvency Assessment\n\n"
        "## Action Steps to Unlock Cash\n"
    )
    system_prompt += SIMPLE_LANGUAGE_INSTRUCTION
    if is_first_year_baseline:
        system_prompt += BASELINE_INSTRUCTION

    user_prompt = (
        f"Period: {period_label}\n"
        f"Previous Comparison Period: {prev_period_label}\n\n"
        f"--- CURRENT PERIOD WORKING CAPITAL DATA ({period_label}) ---\n"
        f"{_format_dict_for_prompt(current_data)}\n\n"
        f"--- PREVIOUS PERIOD WORKING CAPITAL DATA ({prev_period_label}) ---\n"
        f"{_format_dict_for_prompt(previous_data)}\n"
    )

    return system_prompt, user_prompt


def _board_summary_prompt(current_data: dict, previous_data: dict, period_label: str, prev_period_label: str, is_first_year_baseline: bool = False) -> tuple[str, str]:
    system_prompt = (
        "You are an investor relations writer preparing a concise 1-page executive briefing for a Board of Directors.\n"
        "This is a formal STATUS REPORT — concise, objective, and data-driven.\n\n"
        "RULES:\n"
        "1. Maximum 400 words — brevity and executive punch are essential.\n"
        "2. Use bullet points for key performance indicators.\n"
        "3. Frame findings as 'The business demonstrated...' not advisory instructions ('You should...').\n"
        "4. Include concise period-over-period comparison metrics.\n"
        "5. Professional, formal tone. Format currency using ₹ Lakh/Crore notation.\n\n"
        "OUTPUT FORMAT (use these exact Markdown headers):\n"
        "## Executive Summary\n\n"
        "## Financial Performance & Margins\n\n"
        "## Liquidity & Cash Health\n\n"
        "## Strategic Outlook & Key Risks\n"
    )
    system_prompt += SIMPLE_LANGUAGE_INSTRUCTION
    if is_first_year_baseline:
        system_prompt += BASELINE_INSTRUCTION

    user_prompt = (
        f"Period: {period_label}\n"
        f"Previous Comparison Period: {prev_period_label}\n\n"
        f"--- CURRENT PERIOD SUMMARY ({period_label}) ---\n"
        f"{_format_dict_for_prompt(current_data)}\n\n"
        f"--- PREVIOUS PERIOD SUMMARY ({prev_period_label}) ---\n"
        f"{_format_dict_for_prompt(previous_data)}\n"
    )

    return system_prompt, user_prompt

