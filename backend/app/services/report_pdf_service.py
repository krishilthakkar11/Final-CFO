import io
import datetime
import re
from typing import Dict, Any, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, KeepTogether, HRFlowable
)
from reportlab.platypus.doctemplate import PageTemplate, BaseDocTemplate, Frame
from app.services.pdf_service import (
    _get_logo_path, format_inr, INK, INK_SECONDARY, INK_MUTE,
    CANVAS_SOFT, HAIRLINE, PRIMARY, GOLD, WHITE
)

# Color Palette for SaaS Design
COLOR_CRITICAL = colors.HexColor("#dc2626")  # Red
COLOR_IMPROVING = colors.HexColor("#16a34a") # Green
COLOR_WARNING = colors.HexColor("#d97706")   # Amber
COLOR_CARD_BG = colors.HexColor("#f8fafc")   # Slate 50
COLOR_CARD_BORDER = colors.HexColor("#e2e8f0")


def _get_period_highlight_label(from_date_str: str, to_date_str: str) -> Dict[str, str]:
    """
    Returns a human-friendly period label e.g., 'JUNE 2026', 'Q1 FY 2026-27', 'FULL FY 2025-26'.
    Returns a dict with 'short_label' (e.g. 'JUNE 2026') and 'sub_label' (e.g. '01 Jun 2026 to 30 Jun 2026').
    """
    if not from_date_str or not to_date_str:
        return {"short_label": "", "sub_label": ""}
    
    try:
        from_dt = datetime.datetime.strptime(str(from_date_str)[:10], "%Y-%m-%d").date()
        to_dt = datetime.datetime.strptime(str(to_date_str)[:10], "%Y-%m-%d").date()
    except Exception:
        return {"short_label": f"{from_date_str} to {to_date_str}", "sub_label": ""}

    import calendar
    sub_lbl = f"{from_dt.strftime('%d %b %Y')} to {to_dt.strftime('%d %b %Y')}"

    # Single Month check (1st day to last day of same month)
    last_day = calendar.monthrange(from_dt.year, from_dt.month)[1]
    if from_dt.day == 1 and to_dt.day == last_day and from_dt.month == to_dt.month and from_dt.year == to_dt.year:
        return {
            "short_label": from_dt.strftime("%B %Y").upper(),
            "sub_label": sub_lbl
        }

    # Quarters check (Indian FY Apr-Mar)
    fy_year = from_dt.year if from_dt.month >= 4 else from_dt.year - 1
    fy_str = f"FY {fy_year}-{str(fy_year + 1)[2:]}"

    if from_dt.month == 4 and from_dt.day == 1 and to_dt.month == 6 and to_dt.day == 30:
        return {"short_label": f"Q1 {fy_str}", "sub_label": sub_lbl}
    if from_dt.month == 7 and from_dt.day == 1 and to_dt.month == 9 and to_dt.day == 30:
        return {"short_label": f"Q2 {fy_str}", "sub_label": sub_lbl}
    if from_dt.month == 10 and from_dt.day == 1 and to_dt.month == 12 and to_dt.day == 31:
        return {"short_label": f"Q3 {fy_str}", "sub_label": sub_lbl}
    if from_dt.month == 1 and from_dt.day == 1 and to_dt.month == 3 and to_dt.day == 31:
        return {"short_label": f"Q4 {fy_str}", "sub_label": sub_lbl}

    # Full FY check (Apr 1 to Mar 31)
    if from_dt.month == 4 and from_dt.day == 1 and to_dt.month == 3 and to_dt.day == 31 and to_dt.year - from_dt.year == 1:
        return {"short_label": f"FULL {fy_str}", "sub_label": sub_lbl}

    return {"short_label": sub_lbl, "sub_label": ""}


def _header_footer_reports(canvas_obj, doc, company_name: str, report_title: str, period_label: str, period_short_label: str = "", is_general: bool = False):
    """Draws professional running header and footer on every page."""
    canvas_obj.saveState()
    page_width, page_height = A4

    logo_path = _get_logo_path()
    header_text_x = 15 * mm

    if logo_path:
        try:
            canvas_obj.drawImage(
                logo_path,
                15 * mm,
                page_height - 16 * mm,
                width=8.5 * mm,
                height=8.5 * mm,
                preserveAspectRatio=True,
                mask='auto'
            )
            header_text_x = 25 * mm
        except Exception:
            header_text_x = 15 * mm

    firm_name = "Shree Siya"
    client_name = company_name if (company_name and not is_general) else None

    # Line 1: Firm Name
    canvas_obj.setFont("Helvetica-Bold", 8.5)
    canvas_obj.setFillColor(INK)
    canvas_obj.drawString(header_text_x, page_height - 11 * mm, firm_name)

    # Line 2: Selected Client Company Name or Document Title
    if client_name:
        canvas_obj.setFont("Helvetica", 7.5)
        canvas_obj.setFillColor(INK_SECONDARY)
        canvas_obj.drawString(header_text_x, page_height - 15.5 * mm, f"{client_name} • {report_title}")
    elif is_general and report_title:
        canvas_obj.setFont("Helvetica", 7.5)
        canvas_obj.setFillColor(INK_SECONDARY)
        canvas_obj.drawString(header_text_x, page_height - 15.5 * mm, f"Document • {report_title}")

    # Top-right: Highlighted Period label
    canvas_obj.setFont("Helvetica-Bold", 7.5)
    canvas_obj.setFillColor(PRIMARY)
    display_period = f"{period_short_label} ({period_label})" if period_short_label else period_label
    canvas_obj.drawRightString(page_width - 15 * mm, page_height - 11 * mm, display_period)

    # Header line
    canvas_obj.setStrokeColor(HAIRLINE)
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(15 * mm, page_height - 18 * mm, page_width - 15 * mm, page_height - 18 * mm)

    # Footer line
    canvas_obj.line(15 * mm, 12 * mm, page_width - 15 * mm, 12 * mm)

    # Footer text
    canvas_obj.setFont("Helvetica", 6.5)
    canvas_obj.setFillColor(INK_MUTE)
    canvas_obj.drawString(15 * mm, 8 * mm, f"Generated by CFO Lens AI Engine • {datetime.datetime.now().strftime('%d-%b-%Y %H:%M')}")
    canvas_obj.drawRightString(page_width - 15 * mm, 8 * mm, f"Page {doc.page}")

    canvas_obj.restoreState()


def _strip_emoji_and_boxes(text: str) -> str:
    """Strips all multi-byte Unicode emojis, geometric shapes, and box symbols (■, □, 🚨, etc.) that cause square rendering boxes in Helvetica."""
    if not text:
        return ""

    # 1. Normalize em-dashes and en-dashes to standard ASCII hyphens so words never collapse together
    t = text.replace("—", " - ").replace("–", " - ")

    # 2. Strip unicode ranges for symbols, dingbats, box drawing, geometric shapes, emojis (excluding General Punctuation)
    t = re.sub(r'[\u2500-\u2BFF\u2300-\u23FF\u2600-\u27BF]', '', t)
    t = re.sub(r'[\U00010000-\U0010ffff]', '', t)

    # 3. Strip specific leftover square/circle/triangle bullet glyphs and common emojis
    t = re.sub(r'[■□▪▫▲▼●○◆◇◼◻◾◽⬛⬜📌🔴🟢🟡🔵🟣🟠⚪⚫🚨📉📈💥⚠️✅❌🔥⚡]', '', t)

    # 4. Clean up any multi-space artifacts created by replacements
    t = re.sub(r' +', ' ', t)

    return t.strip()


def _format_markdown_inline(text: str) -> str:
    """Converts inline Markdown and colors explicit status badges."""
    if not text:
        return ""

    # Clean emojis & square boxes
    t = _strip_emoji_and_boxes(text)

    # Currency formatting
    t = t.replace("₹", "Rs. ")

    # Only format explicit status tags e.g. [CRITICAL], [HIGH PRIORITY], [IMPROVING], [MONITOR]
    t = re.sub(r'\[(CRITICAL|URGENT|DANGER|ALERT|HIGH PRIORITY)\]', r'<font color="#dc2626"><b>\1</b></font>', t, flags=re.IGNORECASE)
    t = re.sub(r'\[(IMPROVING|STRENGTH|GOOD|OUTPERFORMANCE)\]', r'<font color="#16a34a"><b>\1</b></font>', t, flags=re.IGNORECASE)
    t = re.sub(r'\[(STABLE|FLAT|MONITOR|MEDIUM PRIORITY|LOW PRIORITY)\]', r'<font color="#d97706"><b>\1</b></font>', t, flags=re.IGNORECASE)

    # Markdown Bold & Italic
    t = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)', r'<i>\1</i>', t)

    return t


def _build_kpi_cards(report_data: Dict[str, Any], body_style: ParagraphStyle) -> Optional[Table]:
    """Builds a row of top Executive KPI summary cards across Page 1."""
    report_type = report_data.get("report_type")
    report_data_obj = report_data.get("report_data", {})

    trading = report_data_obj.get("trading", {}) or report_data_obj.get("trading_summary", {})
    cash_flow = report_data_obj.get("cash_flow", {})
    ratios = report_data_obj.get("ratios", {})

    def _extract_kpi_val(val_obj):
        if isinstance(val_obj, dict):
            return val_obj.get("net_amount", 0.0) or val_obj.get("amount", 0.0) or 0.0
        elif isinstance(val_obj, (int, float)) and not isinstance(val_obj, bool):
            return float(val_obj)
        return 0.0

    sales_val = _extract_kpi_val(trading.get("sales_accounts")) or _extract_kpi_val(trading.get("sales"))
    purchases_val = _extract_kpi_val(trading.get("purchase_accounts")) or _extract_kpi_val(trading.get("purchases"))
    net_profit = _extract_kpi_val(trading.get("net_profit"))
    
    has_cash_flow = ("net_flow" in cash_flow) or ("net_cash_flow" in cash_flow)
    cash_net = _extract_kpi_val(cash_flow.get("net_flow")) if "net_flow" in cash_flow else _extract_kpi_val(cash_flow.get("net_cash_flow"))
    cards = []

    if sales_val or net_profit or purchases_val or has_cash_flow:
        # Card 1: Revenue
        c1_val = f"Rs. {format_inr(sales_val)}" if sales_val != 0.0 else "—"
        cards.append({
            "title": "SALES REVENUE",
            "val": c1_val,
            "status": "STABLE",
            "color": COLOR_IMPROVING
        })

        # Card 2: Purchases / Expenses
        c2_val = f"Rs. {format_inr(purchases_val)}" if purchases_val != 0.0 else "—"
        cards.append({
            "title": "PURCHASES",
            "val": c2_val,
            "status": "MONITOR",
            "color": COLOR_WARNING
        })

        # Card 3: Net Profit
        c3_val = f"Rs. {format_inr(net_profit)}" if net_profit != 0.0 else "—"
        c3_color = COLOR_IMPROVING if net_profit >= 0 else COLOR_CRITICAL
        c3_status = "PROFITABLE" if net_profit >= 0 else "LOSS"
        cards.append({
            "title": "NET PROFIT",
            "val": c3_val,
            "status": c3_status,
            "color": c3_color
        })

        # Card 4: Cash Net
        c4_val = f"Rs. {format_inr(cash_net)}" if has_cash_flow else "—"
        c4_color = COLOR_IMPROVING if cash_net >= 0 else COLOR_CRITICAL
        c4_status = "NET INFLOW" if cash_net >= 0 else "CASH DRAIN"
        cards.append({
            "title": "NET CASH FLOW",
            "val": c4_val,
            "status": c4_status,
            "color": c4_color
        })

    if not cards:
        return None

    card_width = 180 * mm / len(cards)

    lbl_style = ParagraphStyle("KPIL", fontName="Helvetica-Bold", fontSize=7, textColor=INK_MUTE, leading=9)
    val_style = ParagraphStyle("KPIV", fontName="Helvetica-Bold", fontSize=10.5, textColor=PRIMARY, leading=13)
    status_style = ParagraphStyle("KPIS", fontName="Helvetica-Bold", fontSize=7, leading=9)

    table_cells = []
    for c in cards:
        status_html = f'<font color="{c["color"].hexval()}"><b>{c["status"]}</b></font>'
        content = [
            Paragraph(c["title"], lbl_style),
            Spacer(1, 1.5 * mm),
            Paragraph(c["val"], val_style),
            Spacer(1, 1.5 * mm),
            Paragraph(status_html, status_style),
        ]
        table_cells.append(content)

    t = Table([table_cells], colWidths=[card_width] * len(cards))
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), COLOR_CARD_BG),
        ('BOX', (0, 0), (-1, -1), 0.5, COLOR_CARD_BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, COLOR_CARD_BORDER),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    return t


def _render_markdown_table(table_lines: List[str], body_style: ParagraphStyle) -> Optional[Table]:
    """Parses raw Markdown table lines into a styled ReportLab Table object with visual indicators."""
    headers = []
    rows = []

    for line in table_lines:
        line_str = line.strip()
        # Skip markdown separator line e.g. |---|---|---|
        if re.match(r'^\|?\s*:?-+:?\s*(\|?\s*:?-+:?\s*)+\|?$', line_str):
            continue

        parts = [p.strip() for p in line_str.split('|')]
        if parts and parts[0] == '':
            parts.pop(0)
        if parts and parts[-1] == '':
            parts.pop()

        if not parts:
            continue

        if not headers:
            headers = parts
        else:
            rows.append(parts)

    if not headers:
        return None

    num_cols = len(headers)
    total_width = 180 * mm

    if num_cols == 2:
        col_widths = [110 * mm, 70 * mm]
    elif num_cols == 3:
        col_widths = [80 * mm, 50 * mm, 50 * mm]
    elif num_cols == 4:
        col_widths = [60 * mm, 40 * mm, 40 * mm, 40 * mm]
    elif num_cols == 5:
        col_widths = [50 * mm, 32 * mm, 32 * mm, 32 * mm, 34 * mm]
    else:
        col_widths = [total_width / num_cols] * num_cols

    th_style = ParagraphStyle("TH", parent=body_style, fontName="Helvetica-Bold", fontSize=8, textColor=WHITE)
    td_style = ParagraphStyle("TD", parent=body_style, fontSize=8, textColor=INK, leading=10)
    td_bold = ParagraphStyle("TDB", parent=body_style, fontName="Helvetica-Bold", fontSize=8, textColor=INK, leading=10)
    td_right = ParagraphStyle("TDR", parent=body_style, fontSize=8, textColor=INK, alignment=TA_RIGHT, leading=10)

    table_data = []

    # Build Header Row
    header_cells = [Paragraph(f"<b>{_format_markdown_inline(h)}</b>", th_style) for h in headers]
    table_data.append(header_cells)

    # Build Data Rows
    for row in rows:
        cells = []
        for c_idx, cell_val in enumerate(row):
            # Strip emojis & box symbols completely
            clean_cell = _strip_emoji_and_boxes(cell_val)
            formatted_val = _format_markdown_inline(clean_cell)

            if c_idx == 0:
                # Column 0 (Category/Particulars): ALWAYS clean dark text, strip any font color tags
                clean_name = re.sub(r'</?font[^>]*>', '', formatted_val)
                cells.append(Paragraph(clean_name, td_style))
            else:
                if c_idx > 0 and (re.search(r'[\d%]|Rs\.', cell_val) or cell_val.startswith('+') or cell_val.startswith('-')):
                    cells.append(Paragraph(formatted_val, td_right))
                elif "<b>" in formatted_val or "<strong>" in formatted_val:
                    cells.append(Paragraph(formatted_val, td_bold))
                else:
                    cells.append(Paragraph(formatted_val, td_style))
        table_data.append(cells)

    t = Table(table_data, colWidths=col_widths, repeatRows=1)

    ts = [
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, HAIRLINE),
    ]

    for r_idx in range(1, len(table_data)):
        if r_idx % 2 == 0:
            ts.append(('BACKGROUND', (0, r_idx), (-1, r_idx), CANVAS_SOFT))

    t.setStyle(TableStyle(ts))
    return t


def generate_report_pdf(report_data: Dict[str, Any]) -> bytes:
    """
    Generates a high-end executive PDF report matching the application design system.
    """
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=22 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    # Custom typography
    h1_style = ParagraphStyle(
        "ReportH1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=PRIMARY,
        leading=16,
        spaceBefore=4 * mm,
        spaceAfter=2 * mm,
    )

    h2_style = ParagraphStyle(
        "ReportH2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=INK,
        leading=14,
        spaceBefore=3.5 * mm,
        spaceAfter=1.5 * mm,
    )

    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=INK,
        leading=13.5,
        spaceAfter=2 * mm,
    )

    bullet_style = ParagraphStyle(
        "ReportBullet",
        parent=body_style,
        leftIndent=10,
        firstLineIndent=-10,
        spaceAfter=1.5 * mm,
    )

    story = []

    # Metadata
    company_name = report_data.get("company_name", "Company Entity")
    report_title = report_data.get("report_title", "AI Financial Statement")
    from_date = report_data.get("from_date", "")
    to_date = report_data.get("to_date", "")
    
    period_info = _get_period_highlight_label(from_date, to_date)
    period_short_label = period_info.get("short_label", "")
    period_sub_label = period_info.get("sub_label", "")
    period_label = period_sub_label if period_sub_label else f"{from_date} to {to_date}"
    generated_at = report_data.get("generated_at", "")[:10] if report_data.get("generated_at") else datetime.date.today().strftime('%Y-%m-%d')

    # Top Banner Header (Page 1)
    logo_path = _get_logo_path()
    firm_p = Paragraph("Shree Siya", ParagraphStyle("F1", fontName="Helvetica-Bold", fontSize=17, textColor=PRIMARY, leading=20))
    client_p = Paragraph(company_name, ParagraphStyle("C1", fontName="Helvetica-Bold", fontSize=12, textColor=INK, leading=15))
    report_p = Paragraph(report_title.upper(), ParagraphStyle("R1", fontName="Helvetica-Bold", fontSize=8.5, textColor=GOLD, leading=11))

    # Highlighted Period Block (Top Right of Page 1 Banner)
    p_badge_title = Paragraph(f"<b>PERIOD: {period_short_label}</b>" if period_short_label else f"<b>PERIOD STATEMENT</b>", ParagraphStyle("PBDG", fontName="Helvetica-Bold", fontSize=8.5, textColor=PRIMARY, alignment=TA_RIGHT, leading=11))
    p_badge_sub = Paragraph(period_sub_label, ParagraphStyle("PSUB", fontName="Helvetica", fontSize=7, textColor=INK_MUTE, alignment=TA_RIGHT, leading=9))

    header_left_cell = [
        firm_p,
        Spacer(1, 2.5 * mm),  # Clear spacing separating Advisory Firm (Shree Siya) from Client Company
        client_p,
        Spacer(1, 1 * mm),
        report_p
    ]

    header_right_cell = [
        p_badge_title,
        Spacer(1, 1 * mm),
        p_badge_sub
    ]

    if logo_path:
        try:
            logo_cell = RLImage(logo_path, width=26 * mm, height=26 * mm, kind='proportional')
        except Exception:
            logo_cell = ""
    else:
        logo_cell = ""

    if logo_cell:
        banner_table = Table([[logo_cell, header_left_cell, header_right_cell]], colWidths=[28 * mm, 92 * mm, 60 * mm])
        banner_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        story.append(banner_table)
    else:
        banner_table = Table([[header_left_cell, header_right_cell]], colWidths=[120 * mm, 60 * mm])
        banner_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        story.append(banner_table)

    story.append(Spacer(1, 1.5 * mm))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceBefore=1 * mm, spaceAfter=3 * mm))

    # Top Executive KPI Cards Bar
    kpi_table = _build_kpi_cards(report_data, body_style)
    if kpi_table:
        story.append(kpi_table)
        story.append(Spacer(1, 3 * mm))

    report_type = report_data.get("report_type")

    # If Trial Balance: Render Structured Table
    if report_type == "trial_balance":
        tb_data = report_data.get("report_data", {})
        ledgers = tb_data.get("ledgers", [])

        story.append(Paragraph("Trial Balance Statement", h1_style))
        story.append(Spacer(1, 1.5 * mm))

        th_s = ParagraphStyle("TBH", fontName="Helvetica-Bold", fontSize=8, textColor=WHITE)
        tb_cell_s = ParagraphStyle("TBC", fontName="Helvetica", fontSize=8, textColor=INK, leading=10)
        tb_cell_r = ParagraphStyle("TBCR", fontName="Helvetica", fontSize=8, textColor=INK, alignment=TA_RIGHT, leading=10)
        tb_tot_s = ParagraphStyle("TBT", fontName="Helvetica-Bold", fontSize=8, textColor=PRIMARY)
        tb_tot_r = ParagraphStyle("TBTR", fontName="Helvetica-Bold", fontSize=8, textColor=PRIMARY, alignment=TA_RIGHT)

        table_rows = [
            [
                Paragraph("<b>Particulars / General Ledger Account</b>", th_s),
                Paragraph("<b>Debit (Rs.)</b>", ParagraphStyle("R1", parent=th_s, alignment=TA_RIGHT)),
                Paragraph("<b>Credit (Rs.)</b>", ParagraphStyle("R2", parent=th_s, alignment=TA_RIGHT)),
            ]
        ]

        for item in ledgers:
            ledger_name = item.get("ledger_name", "")
            debit = item.get("debit", 0.0)
            credit = item.get("credit", 0.0)

            table_rows.append([
                Paragraph(ledger_name, tb_cell_s),
                Paragraph(format_inr(debit) if debit > 0 else "—", tb_cell_r),
                Paragraph(format_inr(credit) if credit > 0 else "—", tb_cell_r),
            ])

        total_debit = tb_data.get("total_debit", 0.0)
        total_credit = tb_data.get("total_credit", 0.0)

        table_rows.append([
            Paragraph("<b>Total Closing Balance</b>", tb_tot_s),
            Paragraph(f"<b>{format_inr(total_debit)}</b>", tb_tot_r),
            Paragraph(f"<b>{format_inr(total_credit)}</b>", tb_tot_r),
        ])

        t = Table(table_rows, colWidths=[100 * mm, 40 * mm, 40 * mm], repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY),
            ('TEXTCOLOR', (0, 0), (-1, 0), WHITE),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('LINEABOVE', (0, -1), (-1, -1), 1, PRIMARY),
            ('LINEBELOW', (0, -1), (-1, -1), 1.5, PRIMARY),
            ('GRID', (0, 0), (-1, -1), 0.5, HAIRLINE),
        ]))
        story.append(t)

    else:
        # AI Narrative PDF Parser
        raw_narrative = report_data.get("narrative") or "No narrative generated."
        raw_lines = raw_narrative.split("\n")

        line_idx = 0
        num_lines = len(raw_lines)

        while line_idx < num_lines:
            line_str = raw_lines[line_idx].strip()

            if not line_str or line_str == "---":
                line_idx += 1
                continue

            # Detect Markdown Table
            if line_str.startswith("|") and line_str.endswith("|") and "|" in line_str[1:-1]:
                table_lines = []
                while line_idx < num_lines and raw_lines[line_idx].strip().startswith("|"):
                    table_lines.append(raw_lines[line_idx].strip())
                    line_idx += 1

                rendered_table = _render_markdown_table(table_lines, body_style)
                if rendered_table:
                    story.append(Spacer(1, 1.5 * mm))
                    story.append(rendered_table)
                    story.append(Spacer(1, 2 * mm))
                continue

            # Heading 1
            if line_str.startswith("# "):
                clean_h = _strip_emoji_and_boxes(line_str[2:].strip())
                header_text = _format_markdown_inline(clean_h)
                story.append(Paragraph(header_text, h1_style))
                line_idx += 1
                continue

            # Heading 2 / 3
            if line_str.startswith("## ") or line_str.startswith("### "):
                clean_h = _strip_emoji_and_boxes(line_str.lstrip("#").strip())
                header_text = _format_markdown_inline(clean_h)
                story.append(Paragraph(header_text, h2_style))
                line_idx += 1
                continue

            # Bullet points
            if line_str.startswith("- ") or line_str.startswith("* "):
                clean_b = _strip_emoji_and_boxes(line_str[2:].strip())
                bullet_text = _format_markdown_inline(clean_b)
                story.append(Paragraph(f"• &nbsp; {bullet_text}", bullet_style))
                line_idx += 1
                continue

            # Numbered list
            num_match = re.match(r'^(\d+)\.\s+(.*)$', line_str)
            if num_match:
                num_val = num_match.group(1)
                clean_num = _strip_emoji_and_boxes(num_match.group(2))
                num_text = _format_markdown_inline(clean_num)
                story.append(Paragraph(f"<b>{num_val}.</b> &nbsp; {num_text}", bullet_style))
                line_idx += 1
                continue

            # Regular paragraph text
            clean_p = _strip_emoji_and_boxes(line_str)
            formatted_text = _format_markdown_inline(clean_p)
            story.append(Paragraph(formatted_text, body_style))
            line_idx += 1

    # Build Doc with Running Header and Footer
    doc.build(
        story,
        onFirstPage=lambda c, d: _header_footer_reports(c, d, company_name, report_title, period_label, period_short_label),
        onLaterPages=lambda c, d: _header_footer_reports(c, d, company_name, report_title, period_label, period_short_label),
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


def build_message_analysis_pdf(
    company_name: str | None,
    message_content: str,
    title: str = "Financial Analysis Export",
    generated_at: str | None = None,
    is_general: bool = False,
) -> bytes:
    """
    Generates a branded, executive PDF report from any AI assistant message analysis.
    Uses the exact same typography, firm header, logo, and table styling as official reports.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=22 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    h1_style = ParagraphStyle(
        "MsgH1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=PRIMARY,
        leading=16,
        spaceBefore=4 * mm,
        spaceAfter=2 * mm,
    )

    h2_style = ParagraphStyle(
        "MsgH2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=INK,
        leading=14,
        spaceBefore=3.5 * mm,
        spaceAfter=1.5 * mm,
    )

    body_style = ParagraphStyle(
        "MsgBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=INK,
        leading=13.5,
        spaceAfter=2 * mm,
    )

    bullet_style = ParagraphStyle(
        "MsgBullet",
        parent=body_style,
        leftIndent=10,
        firstLineIndent=-10,
        spaceAfter=1.5 * mm,
    )

    story = []

    date_str = generated_at or datetime.date.today().strftime('%d %b %Y')
    report_title = title if title else "CFO Lens AI Financial Analysis"

    # Top Banner Header (Page 1) — ONLY for specific company mode (Omitted in General Mode)
    if not is_general:
        logo_path = _get_logo_path()
        firm_p = Paragraph("Shree Siya", ParagraphStyle("MF1", fontName="Helvetica-Bold", fontSize=16, textColor=PRIMARY, leading=19))
        client_p = Paragraph(company_name or "Client Company", ParagraphStyle("MC1", fontName="Helvetica-Bold", fontSize=12, textColor=INK, leading=15))
        report_p = Paragraph(report_title.upper(), ParagraphStyle("MR1", fontName="Helvetica-Bold", fontSize=8.5, textColor=GOLD, leading=11))

        p_badge_title = Paragraph("<b>AI ANALYSIS REPORT</b>", ParagraphStyle("MPBDG", fontName="Helvetica-Bold", fontSize=8.5, textColor=PRIMARY, alignment=TA_RIGHT, leading=11))
        p_badge_sub = Paragraph(f"Generated: {date_str}", ParagraphStyle("MPSUB", fontName="Helvetica", fontSize=7, textColor=INK_MUTE, alignment=TA_RIGHT, leading=9))

        header_left_cell = [
            firm_p,
            Spacer(1, 2 * mm),
            client_p,
            Spacer(1, 1 * mm),
            report_p
        ]

        header_right_cell = [
            p_badge_title,
            Spacer(1, 1 * mm),
            p_badge_sub
        ]

        if logo_path:
            try:
                from reportlab.platypus import Image as RLImage
                logo_cell = RLImage(logo_path, width=24 * mm, height=24 * mm, kind='proportional')
            except Exception:
                logo_cell = ""
        else:
            logo_cell = ""

        if logo_cell:
            banner_table = Table([[logo_cell, header_left_cell, header_right_cell]], colWidths=[26 * mm, 94 * mm, 60 * mm])
        else:
            banner_table = Table([[header_left_cell, header_right_cell]], colWidths=[120 * mm, 60 * mm])

        banner_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        story.append(banner_table)
        story.append(Spacer(1, 1.5 * mm))
        story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceBefore=1 * mm, spaceAfter=3 * mm))
    else:
        # In General Mode, start clean right below running header
        story.append(Spacer(1, 2 * mm))

    # Parse and add markdown narrative & tables
    if message_content:
        clean_text = message_content.replace("\r\n", "\n").replace("\r", "\n")
        raw_lines = clean_text.split("\n")
        line_idx = 0
        num_lines = len(raw_lines)

        while line_idx < num_lines:
            line_str = raw_lines[line_idx].strip()

            if not line_str:
                line_idx += 1
                continue

            # Detect Markdown Table
            if line_str.startswith("|") and line_str.endswith("|") and "|" in line_str[1:-1]:
                table_lines = []
                while line_idx < num_lines and raw_lines[line_idx].strip().startswith("|"):
                    table_lines.append(raw_lines[line_idx].strip())
                    line_idx += 1

                rendered_table = _render_markdown_table(table_lines, body_style)
                if rendered_table:
                    story.append(Spacer(1, 1.5 * mm))
                    story.append(rendered_table)
                    story.append(Spacer(1, 2 * mm))
                continue

            # Heading 1
            if line_str.startswith("# "):
                clean_h = _strip_emoji_and_boxes(line_str[2:].strip())
                header_text = _format_markdown_inline(clean_h)
                story.append(Paragraph(header_text, h1_style))
                line_idx += 1
                continue

            # Heading 2 / 3
            if line_str.startswith("## ") or line_str.startswith("### "):
                clean_h = _strip_emoji_and_boxes(line_str.lstrip("#").strip())
                header_text = _format_markdown_inline(clean_h)
                story.append(Paragraph(header_text, h2_style))
                line_idx += 1
                continue

            # Bullet points
            if line_str.startswith("- ") or line_str.startswith("* "):
                clean_b = _strip_emoji_and_boxes(line_str[2:].strip())
                bullet_text = _format_markdown_inline(clean_b)
                story.append(Paragraph(f"• &nbsp; {bullet_text}", bullet_style))
                line_idx += 1
                continue

            # Numbered list
            num_match = re.match(r'^(\d+)\.\s+(.*)$', line_str)
            if num_match:
                num_val = num_match.group(1)
                clean_num = _strip_emoji_and_boxes(num_match.group(2))
                num_text = _format_markdown_inline(clean_num)
                story.append(Paragraph(f"<b>{num_val}.</b> &nbsp; {num_text}", bullet_style))
                line_idx += 1
                continue

            # Regular paragraph text
            clean_p = _strip_emoji_and_boxes(line_str)
            formatted_text = _format_markdown_inline(clean_p)
            story.append(Paragraph(formatted_text, body_style))
            line_idx += 1

    # Build Doc with Running Header and Footer
    doc.build(
        story,
        onFirstPage=lambda c, d: _header_footer_reports(c, d, company_name, report_title, date_str, "ANALYSIS EXPORT", is_general=is_general),
        onLaterPages=lambda c, d: _header_footer_reports(c, d, company_name, report_title, date_str, "ANALYSIS EXPORT", is_general=is_general),
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

