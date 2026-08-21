"""
Deterministic date resolver for natural language period phrases.
Converts "last month", "Q2", "this FY" etc. to exact (from_date, to_date) tuples.

Uses Indian Financial Year: April 1 to March 31.
Q1 = Apr-Jun, Q2 = Jul-Sep, Q3 = Oct-Dec, Q4 = Jan-Mar.

Only falls back to LLM for genuinely ambiguous date expressions.
"""
import re
import datetime
import calendar
from typing import Optional


def resolve_period(phrase: str, reference_date: datetime.date | None = None) -> Optional[tuple[datetime.date, datetime.date]]:
    """
    Attempts to resolve a natural language period phrase to (from_date, to_date).
    
    Returns:
        (from_date, to_date) if the phrase was resolved deterministically.
        None if the phrase is too ambiguous and needs LLM fallback.
    
    Examples:
        "last month"        → (2026-06-01, 2026-06-30)
        "this month"        → (2026-07-01, 2026-07-31)
        "Q1" or "Q1 FY"    → (2026-04-01, 2026-06-30)
        "last quarter"      → previous Indian FY quarter
        "this FY"           → (2026-04-01, 2027-03-31)
        "June" or "June 26" → (2026-06-01, 2026-06-30)
        "April to June"     → (2026-04-01, 2026-06-30)
    """
    today = reference_date or datetime.date.today()
    phrase_lower = phrase.strip().lower()
    
    # ─── "last month" / "previous month" ───
    if phrase_lower in ("last month", "previous month", "prev month"):
        prev_month = today.month - 1 if today.month > 1 else 12
        prev_year = today.year if today.month > 1 else today.year - 1
        return _get_month(prev_year, prev_month)
    
    # ─── "this month" / "current month" ───
    if phrase_lower in ("this month", "current month"):
        return _get_month(today.year, today.month)
    
    # ─── Named month: "June", "June 2026", "Jun 26", "Jun 2026" ───
    month_match = re.match(
        r'^(january|february|march|april|may|june|july|august|september|october|november|december|'
        r'jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)'
        r'(?:\s+(\d{2,4}))?$',
        phrase_lower
    )
    if month_match:
        month_name = month_match.group(1)
        year_str = month_match.group(2)
        month_num = _month_name_to_num(month_name)
        if month_num:
            year = _parse_year(year_str) if year_str else today.year
            return _get_month(year, month_num)
    
    # ─── "this quarter" / "current quarter" ───
    if phrase_lower in ("this quarter", "current quarter"):
        return _get_fy_quarter_for_date(today)
    
    # ─── "last quarter" / "previous quarter" ───
    if phrase_lower in ("last quarter", "previous quarter", "prev quarter"):
        current_q_start, _ = _get_fy_quarter_for_date(today)
        prev_month_in_prev_q = current_q_start - datetime.timedelta(days=1)
        return _get_fy_quarter_for_date(prev_month_in_prev_q)
    
    # ─── "Q1", "Q2", "Q3", "Q4" (optionally with FY year) ───
    q_match = re.match(r'^q([1-4])(?:\s+(?:fy\s*)?(\d{2,4}(?:-\d{2,4})?))?$', phrase_lower)
    if q_match:
        q_num = int(q_match.group(1))
        fy_str = q_match.group(2)
        fy_start_year = _parse_fy_year(fy_str) if fy_str else _current_fy_start_year(today)
        return _get_fy_quarter(fy_start_year, q_num)
    
    # ─── "this year" / "this FY" / "this financial year" / "current FY" ───
    if phrase_lower in ("this year", "this fy", "this financial year", "current fy", "current year", "current financial year"):
        fy_start = _current_fy_start_year(today)
        return (datetime.date(fy_start, 4, 1), datetime.date(fy_start + 1, 3, 31))
    
    # ─── "last year" / "last FY" / "previous FY" ───
    if phrase_lower in ("last year", "last fy", "previous fy", "prev fy", "last financial year"):
        fy_start = _current_fy_start_year(today) - 1
        return (datetime.date(fy_start, 4, 1), datetime.date(fy_start + 1, 3, 31))
    
    # ─── Explicit FY: "fy 25-26", "fy 2025-26", "2025-26", "fy25-26" ───
    fy_match = re.search(r'(?:fy\s*)?(\d{2,4})\s*-\s*(\d{2,4})', phrase_lower)
    if fy_match:
        start_yr = _parse_year(fy_match.group(1))
        end_yr = _parse_year(fy_match.group(2))
        if end_yr == start_yr + 1 or end_yr == (start_yr + 1) % 100:
            return (datetime.date(start_yr, 4, 1), datetime.date(start_yr + 1, 3, 31))

    # ─── "YTD" / "year to date" ───
    if phrase_lower in ("ytd", "year to date"):
        fy_start = _current_fy_start_year(today)
        return (datetime.date(fy_start, 4, 1), today)
    
    # ─── Could not resolve deterministically ───
    return None


def extract_and_resolve_period(text: str, reference_date: datetime.date | None = None) -> Optional[tuple[datetime.date, datetime.date]]:
    """
    Scans a full sentence or user prompt for any period expressions and resolves it.
    
    Examples:
        "how was my fy 25-26"           → (2025-04-01, 2026-03-31)
        "show me P&L for Q1"            → (2026-04-01, 2026-06-30)
        "what were expenses in June 25" → (2025-06-01, 2025-06-30)
        "how did we do last year"       → (2025-04-01, 2026-03-31)
    """
    if not text:
        return None
    today = reference_date or datetime.date.today()
    text_lower = text.strip().lower()

    # 1. Check direct resolve first
    direct = resolve_period(text_lower, today)
    if direct:
        return direct

    # 2. Check Quarter + FY in text (including ordinal quarters like "2nd quarter", "3rd quarter", "Q2 and Q3")
    # Ordinal conversions: "1st" -> "q1", "2nd" -> "q2", "3rd" -> "q3", "4th" -> "q4"
    normalized_q_text = text_lower
    normalized_q_text = re.sub(r'\b1st\s+qu?art?er\b', 'q1', normalized_q_text)
    normalized_q_text = re.sub(r'\b2nd\s+qu?art?er\b', 'q2', normalized_q_text)
    normalized_q_text = re.sub(r'\b3rd\s+qu?art?er\b', 'q3', normalized_q_text)
    normalized_q_text = re.sub(r'\b4th\s+qu?art?er\b', 'q4', normalized_q_text)

    # Check for quarter ranges like "q2 and q3", "q2 to q3", "2nd and 3rd quarter"
    multi_q_match = re.search(r'\bq([1-4])\s*(?:and|to|vs|&|-)\s*q([1-4])\b(?:\s+(?:of\s+|in\s+)?(?:fy\s*)?(\d{2,4}(?:-\d{2,4})?))?', normalized_q_text)
    if multi_q_match:
        q_start = int(multi_q_match.group(1))
        q_end = int(multi_q_match.group(2))
        fy_str = multi_q_match.group(3)
        fy_start_year = _parse_fy_year(fy_str) if fy_str else _current_fy_start_year(today)
        start_date, _ = _get_fy_quarter(fy_start_year, min(q_start, q_end))
        _, end_date = _get_fy_quarter(fy_start_year, max(q_start, q_end))
        return (start_date, end_date)

    q_fy_match = re.search(r'\bq([1-4])\b(?:\s+(?:of\s+|in\s+)?(?:fy\s*)?(\d{2,4}(?:-\d{2,4})?))?', normalized_q_text)
    if q_fy_match:
        q_num = int(q_fy_match.group(1))
        fy_str = q_fy_match.group(2)
        fy_start_year = _parse_fy_year(fy_str) if fy_str else _current_fy_start_year(today)
        return _get_fy_quarter(fy_start_year, q_num)

    # 3. Check explicit FY pattern in text: "fy 25-26", "fy 2025-26", "2025-26"
    fy_match = re.search(r'(?:fy\s*)?(\d{2,4})\s*-\s*(\d{2,4})', text_lower)
    if fy_match:
        start_yr = _parse_year(fy_match.group(1))
        end_yr = _parse_year(fy_match.group(2))
        if end_yr == start_yr + 1 or end_yr == (start_yr + 1) % 100:
            return (datetime.date(start_yr, 4, 1), datetime.date(start_yr + 1, 3, 31))

    # 4. Check phrases in text
    phrases = [
        "last year", "last fy", "previous fy", "prev fy", "last financial year",
        "this year", "this fy", "this financial year", "current fy", "current financial year",
        "last quarter", "previous quarter", "prev quarter",
        "this quarter", "current quarter",
        "last month", "previous month", "prev month",
        "this month", "current month",
        "ytd", "year to date"
    ]
    for p in phrases:
        if re.search(r'\b' + re.escape(p) + r'\b', text_lower):
            resolved = resolve_period(p, today)
            if resolved:
                return resolved

    # 5. Check named month + year in text: "in june 2025", "for july 25"
    m_match = re.search(
        r'\b(january|february|march|april|may|june|july|august|september|october|november|december|'
        r'jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\b(?:\s+(\d{2,4}))?',
        text_lower
    )
    if m_match:
        month_name = m_match.group(1)
        year_str = m_match.group(2)
        month_num = _month_name_to_num(month_name)
        if month_num:
            year = _parse_year(year_str) if year_str else today.year
            return _get_month(year, month_num)

    return None



def get_previous_period(from_date: datetime.date, to_date: datetime.date) -> tuple[datetime.date, datetime.date]:
    """
    Calculates the previous equivalent period for comparison.
    Mirrors report_service._compute_previous_period() logic.
    """
    # Full single calendar month
    last_day = calendar.monthrange(from_date.year, from_date.month)[1]
    if (from_date.day == 1 and to_date.day == last_day 
        and from_date.month == to_date.month and from_date.year == to_date.year):
        prev_month = from_date.month - 1 if from_date.month > 1 else 12
        prev_year = from_date.year if from_date.month > 1 else from_date.year - 1
        prev_last_day = calendar.monthrange(prev_year, prev_month)[1]
        return (datetime.date(prev_year, prev_month, 1), datetime.date(prev_year, prev_month, prev_last_day))
    
    # Indian FY Quarters
    fy_quarters = [
        (4, 1, 6, 30), (7, 1, 9, 30), (10, 1, 12, 31), (1, 1, 3, 31)
    ]
    for fm, fd, tm, td in fy_quarters:
        if from_date.month == fm and from_date.day == fd and to_date.month == tm and to_date.day == td:
            prev_q_end = from_date - datetime.timedelta(days=1)
            return _get_fy_quarter_for_date(prev_q_end)
    
    # Full Indian FY
    if (from_date.month == 4 and from_date.day == 1 and to_date.month == 3 
        and to_date.day == 31 and to_date.year - from_date.year == 1):
        return (datetime.date(from_date.year - 1, 4, 1), datetime.date(from_date.year, 3, 31))
    
    # Fallback: same duration immediately before
    duration = (to_date - from_date).days + 1
    prev_to = from_date - datetime.timedelta(days=1)
    prev_from = prev_to - datetime.timedelta(days=duration - 1)
    return (prev_from, prev_to)


# ─── Internal Helpers ──────────────────────────────────────────────

def _get_month(year: int, month: int, override_year: int | None = None) -> tuple[datetime.date, datetime.date]:
    """Returns (first_day, last_day) for a given month."""
    if override_year is not None:
        year = override_year
    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1
    last_day = calendar.monthrange(year, month)[1]
    return (datetime.date(year, month, 1), datetime.date(year, month, last_day))


def _current_fy_start_year(today: datetime.date) -> int:
    """Returns the calendar year in which the current Indian FY started."""
    return today.year if today.month >= 4 else today.year - 1


def _get_fy_quarter(fy_start_year: int, q_num: int) -> tuple[datetime.date, datetime.date]:
    """Returns (from_date, to_date) for Indian FY quarter."""
    if q_num == 1:
        return (datetime.date(fy_start_year, 4, 1), datetime.date(fy_start_year, 6, 30))
    elif q_num == 2:
        return (datetime.date(fy_start_year, 7, 1), datetime.date(fy_start_year, 9, 30))
    elif q_num == 3:
        return (datetime.date(fy_start_year, 10, 1), datetime.date(fy_start_year, 12, 31))
    else:  # Q4
        return (datetime.date(fy_start_year + 1, 1, 1), datetime.date(fy_start_year + 1, 3, 31))


def _get_fy_quarter_for_date(d: datetime.date) -> tuple[datetime.date, datetime.date]:
    """Returns the Indian FY quarter that contains the given date."""
    fy_start = _current_fy_start_year(d)
    if d.month in (4, 5, 6):
        return _get_fy_quarter(fy_start, 1)
    elif d.month in (7, 8, 9):
        return _get_fy_quarter(fy_start, 2)
    elif d.month in (10, 11, 12):
        return _get_fy_quarter(fy_start, 3)
    else:
        return _get_fy_quarter(fy_start, 4)


def _month_name_to_num(name: str) -> int | None:
    """Converts month name (full or abbreviated) to number."""
    months = {
        'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
        'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6,
        'jul': 7, 'july': 7, 'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
        'oct': 10, 'october': 10, 'nov': 11, 'november': 11, 'dec': 12, 'december': 12,
    }
    return months.get(name.lower())


def _parse_year(year_str: str) -> int:
    """Parses '26' → 2026 or '2026' → 2026."""
    y = int(year_str)
    return y + 2000 if y < 100 else y


def _parse_fy_year(fy_str: str) -> int:
    """Parses FY strings like '2025-26', '25-26', '2026' to FY start year."""
    parts = fy_str.replace(' ', '').split('-')
    y = int(parts[0])
    return y + 2000 if y < 100 else y
