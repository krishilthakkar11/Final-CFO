"""
PDF Report Generation Service for CFO Lens.

Generates professional, LLM-analysis-ready financial reports using ReportLab.
Each report contains 8 pages: Cover, Executive Summary, P&L, Balance Sheet,
Cash Flow, Monthly Trends, Receivables/Payables, and Financial Ratios.
"""
import os
import io
import datetime
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    PageBreak, KeepTogether, Image as RLImage
)
from reportlab.platypus.doctemplate import PageTemplate, BaseDocTemplate, Frame
from reportlab.platypus.flowables import Flowable


# ─── Logo Helper ─────────────────────────────────────────────────────────────

def _get_logo_path() -> Optional[str]:
    """Find company logo image file path."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(os.path.dirname(current_dir), "assets", "logo.jpeg"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(current_dir))), "WhatsApp Image 2026-07-25 at 10.32.13 PM.jpeg"),
        os.path.join(os.getcwd(), "WhatsApp Image 2026-07-25 at 10.32.13 PM.jpeg"),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


# ─── Design Tokens ───────────────────────────────────────────────────────────
INK = colors.HexColor("#0d253d")           # Royal Navy
INK_SECONDARY = colors.HexColor("#273951") # Dark Slate Navy
INK_MUTE = colors.HexColor("#64748d")      # Slate Gray
CANVAS_SOFT = colors.HexColor("#f8fafc")   # Subtle Slate surface
HAIRLINE = colors.HexColor("#e2e8f0")      # Subtle hairline border
PRIMARY = colors.HexColor("#0d253d")       # Royal Navy (matches dashboard theme)
GOLD = colors.HexColor("#c59b27")          # Warm Gold accent from logo
EMERALD = colors.HexColor("#10b981")
ROSE = colors.HexColor("#ef4444")
SKY = colors.HexColor("#0ea5e9")
WHITE = colors.white


# ─── Number Formatting ───────────────────────────────────────────────────────

def format_inr(value: float, decimals: int = 2) -> str:
    """Format a number in Indian numbering system (XX,XX,XXX.XX)."""
    if value is None or value != value:  # NaN check
        return "—"
    
    abs_val = abs(value)
    
    if decimals == 0:
        int_part = str(int(round(abs_val)))
    else:
        int_part = str(int(abs_val))
    
    dec_part = ""
    if decimals > 0:
        dec_part = "." + f"{abs_val:.{decimals}f}".split(".")[1]  # Get .XX part
    
    # Indian grouping: last 3 digits, then groups of 2
    if len(int_part) <= 3:
        formatted = int_part
    else:
        last3 = int_part[-3:]
        remaining = int_part[:-3]
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        formatted = ",".join(groups) + "," + last3
    
    result = formatted + dec_part
    if value < 0:
        result = f"-{result}"
    return result


def format_inr_with_sign(value: float, decimals: int = 2) -> str:
    """Format with Dr/Cr suffix."""
    if value is None or value != value:
        return "—"
    suffix = "Dr" if value >= 0 else "Cr"
    return f"{format_inr(abs(value), decimals)} {suffix}"


# ─── Styles ──────────────────────────────────────────────────────────────────

def _build_styles():
    styles = getSampleStyleSheet()
    
    styles.add(ParagraphStyle(
        "CoverTitle",
        fontName="Helvetica-Bold",
        fontSize=28,
        textColor=INK,
        spaceAfter=6 * mm,
        leading=34,
    ))
    styles.add(ParagraphStyle(
        "CoverSubtitle",
        fontName="Helvetica",
        fontSize=14,
        textColor=INK_SECONDARY,
        spaceAfter=3 * mm,
        leading=18,
    ))
    styles.add(ParagraphStyle(
        "CoverMeta",
        fontName="Helvetica",
        fontSize=10,
        textColor=INK_MUTE,
        spaceAfter=2 * mm,
    ))
    styles.add(ParagraphStyle(
        "CoverFirmName",
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=INK,
        spaceAfter=1 * mm,
        leading=26,
    ))
    styles.add(ParagraphStyle(
        "CoverClientName",
        fontName="Helvetica-Bold",
        fontSize=13,
        textColor=INK_SECONDARY,
        spaceAfter=2 * mm,
        leading=17,
    ))
    styles.add(ParagraphStyle(
        "CoverSubtitleNew",
        fontName="Helvetica",
        fontSize=9.5,
        textColor=INK_MUTE,
        spaceAfter=1 * mm,
        leading=13,
    ))
    styles.add(ParagraphStyle(
        "CoverMetaLabel",
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=INK_MUTE,
        leading=11,
    ))
    styles.add(ParagraphStyle(
        "CoverMetaValue",
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=INK,
        leading=12,
    ))
    styles.add(ParagraphStyle(
        "SectionTitle",
        fontName="Helvetica-Bold",
        fontSize=14,
        textColor=INK,
        spaceBefore=4 * mm,
        spaceAfter=3 * mm,
    ))
    styles.add(ParagraphStyle(
        "SubSection",
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=INK_SECONDARY,
        spaceBefore=3 * mm,
        spaceAfter=2 * mm,
    ))
    styles.add(ParagraphStyle(
        "BodyText2",
        fontName="Helvetica",
        fontSize=9,
        textColor=INK_SECONDARY,
        leading=12,
    ))
    styles.add(ParagraphStyle(
        "Disclaimer",
        fontName="Helvetica-Oblique",
        fontSize=8,
        textColor=INK_MUTE,
        spaceBefore=6 * mm,
        leading=11,
    ))
    styles.add(ParagraphStyle(
        "TableHeader",
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=WHITE,
    ))
    styles.add(ParagraphStyle(
        "CellText",
        fontName="Helvetica",
        fontSize=8,
        textColor=INK,
        leading=10,
    ))
    styles.add(ParagraphStyle(
        "CellBold",
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=INK,
        leading=10,
    ))
    styles.add(ParagraphStyle(
        "CellRight",
        fontName="Helvetica",
        fontSize=8,
        textColor=INK,
        alignment=TA_RIGHT,
        leading=10,
    ))
    styles.add(ParagraphStyle(
        "CellRightBold",
        fontName="Helvetica-Bold",
        fontSize=8,
        textColor=INK,
        alignment=TA_RIGHT,
        leading=10,
    ))
    styles.add(ParagraphStyle(
        "CellIndent",
        fontName="Helvetica",
        fontSize=8,
        textColor=INK_SECONDARY,
        leftIndent=12,
        leading=10,
    ))
    styles.add(ParagraphStyle(
        "FooterText",
        fontName="Helvetica",
        fontSize=7,
        textColor=INK_MUTE,
    ))
    return styles


# ─── Reusable Table Builder ──────────────────────────────────────────────────

def _make_table(headers: List[str], rows: List[List], col_widths: List[float],
                right_align_cols: Optional[List[int]] = None,
                bold_rows: Optional[List[int]] = None,
                styles_obj=None) -> Table:
    """Build a styled table with zebra striping."""
    if right_align_cols is None:
        right_align_cols = list(range(1, len(headers)))
    if bold_rows is None:
        bold_rows = []

    s = styles_obj or _build_styles()

    # Build header row
    header_row = []
    for i, h in enumerate(headers):
        alignment = TA_RIGHT if i in right_align_cols else TA_LEFT
        header_row.append(Paragraph(h, ParagraphStyle(
            f"_hdr_{i}", parent=s["TableHeader"], alignment=alignment
        )))

    # Build data rows
    data_rows = [header_row]
    for row_idx, row in enumerate(rows):
        cells = []
        is_bold = row_idx in bold_rows
        for col_idx, cell_val in enumerate(row):
            text_val = str(cell_val) if cell_val is not None else ""
            if col_idx in right_align_cols:
                style_name = "CellRightBold" if is_bold else "CellRight"
            elif col_idx == 0 and is_bold:
                style_name = "CellBold"
            elif col_idx == 0 and not is_bold and text_val.startswith("  "):
                style_name = "CellIndent"
                text_val = text_val.strip()
            else:
                style_name = "CellBold" if is_bold else "CellText"
            cells.append(Paragraph(text_val, s[style_name]))
        data_rows.append(cells)

    table = Table(data_rows, colWidths=col_widths, repeatRows=1)

    # Base style
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 1), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.5, HAIRLINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]

    # Zebra striping
    for i in range(1, len(data_rows)):
        if (i - 1) % 2 == 1:
            ts.append(("BACKGROUND", (0, i), (-1, i), CANVAS_SOFT))

    # Bold row highlighting
    for br in bold_rows:
        row_i = br + 1  # +1 for header
        if row_i < len(data_rows):
            ts.append(("BACKGROUND", (0, row_i), (-1, row_i), colors.HexColor("#eef2f7")))
            ts.append(("LINEABOVE", (0, row_i), (-1, row_i), 1, INK_MUTE))

    table.setStyle(TableStyle(ts))
    return table


# ─── Tally-style date formatting ─────────────────────────────────────────────

def _format_date(d) -> str:
    if isinstance(d, str):
        d = datetime.datetime.strptime(d, "%Y-%m-%d").date()
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
              "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    return f"{d.day}-{months[d.month - 1]}-{d.year}"


def _fy_label(from_date, to_date) -> str:
    """Generate FY label like 'FY 2025-26'."""
    if isinstance(from_date, str):
        from_date = datetime.datetime.strptime(from_date, "%Y-%m-%d").date()
    if isinstance(to_date, str):
        to_date = datetime.datetime.strptime(to_date, "%Y-%m-%d").date()
    return f"FY {from_date.year}-{str(to_date.year)[-2:]}"


# ─── Page Header/Footer Callback ─────────────────────────────────────────────

def _header_footer(canvas_obj, doc, company_name: str, period_label: str):
    """Draw consistent header and footer with logo on every page except cover."""
    canvas_obj.saveState()
    page_width, page_height = A4
    
    logo_path = _get_logo_path()
    header_text_x = 15 * mm
    
    if logo_path:
        try:
            # Draw small logo thumbnail in top-left header (8.5mm x 8.5mm)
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
    client_name = company_name or ""

    # Line 1: Firm Name (Shree Siya)
    canvas_obj.setFont("Helvetica-Bold", 8.5)
    canvas_obj.setFillColor(INK)
    canvas_obj.drawString(header_text_x, page_height - 11 * mm, firm_name)

    # Line 2: Selected Client Company Name (below Shree Siya)
    if client_name and client_name.lower() != "shree siya":
        canvas_obj.setFont("Helvetica", 7.5)
        canvas_obj.setFillColor(INK_SECONDARY)
        canvas_obj.drawString(header_text_x, page_height - 15.5 * mm, client_name)

    # Top-right: Period label
    canvas_obj.setFont("Helvetica", 7)
    canvas_obj.setFillColor(INK_MUTE)
    canvas_obj.drawRightString(page_width - 15 * mm, page_height - 11 * mm, period_label)
    
    # Header line
    canvas_obj.setStrokeColor(HAIRLINE)
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(15 * mm, page_height - 18 * mm, page_width - 15 * mm, page_height - 18 * mm)
    
    # Footer line
    canvas_obj.line(15 * mm, 12 * mm, page_width - 15 * mm, 12 * mm)
    
    # Footer text
    canvas_obj.setFont("Helvetica", 6)
    canvas_obj.setFillColor(INK_MUTE)
    canvas_obj.drawString(15 * mm, 8 * mm, f"Generated by CFO Lens • {datetime.datetime.now().strftime('%d-%b-%Y %H:%M')}")
    canvas_obj.drawRightString(page_width - 15 * mm, 8 * mm, f"Page {doc.page}")
    
    canvas_obj.restoreState()


# ═══════════════════════════════════════════════════════════════════════════════
# PDF REPORT GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

class PDFReportGenerator:
    """Generates a multi-page financial report PDF."""

    def __init__(self, company_name: str, from_date: str, to_date: str,
                 company_start_date: str = None):
        self.company_name = company_name
        self.from_date = from_date
        self.to_date = to_date
        self.company_start_date = company_start_date
        self.period_label = f"{_format_date(from_date)} to {_format_date(to_date)}"
        self.styles = _build_styles()
        self.page_width, self.page_height = A4
        self.content_width = self.page_width - 30 * mm  # 15mm margins

    def generate(self, data: Dict[str, Any]) -> bytes:
        """Generate complete PDF report and return as bytes."""
        buffer = io.BytesIO()
        
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=20 * mm,
            bottomMargin=18 * mm,
        )

        elements = []
        
        # Page 1: Cover
        elements.extend(self._build_cover())
        elements.append(PageBreak())
        
        # Page 2: Executive Summary
        elements.extend(self._build_executive_summary(data))
        elements.append(PageBreak())
        
        # Page 3: Profit & Loss
        elements.extend(self._build_profit_loss(data))
        elements.append(PageBreak())
        
        # Page 4: Balance Sheet
        elements.extend(self._build_balance_sheet(data))
        elements.append(PageBreak())
        
        # Page 5: Cash Flow
        elements.extend(self._build_cash_flow(data))
        elements.append(PageBreak())
        
        # Page 6: Monthly Trends
        elements.extend(self._build_monthly_trends(data))
        elements.append(PageBreak())
        
        # Page 7: Financial Ratios
        elements.extend(self._build_ratios(data))

        company_name = self.company_name
        period_label = self.period_label
        
        doc.build(
            elements,
            onFirstPage=lambda c, d: None,  # Cover page has no header/footer
            onLaterPages=lambda c, d: _header_footer(c, d, company_name, period_label),
        )

        return buffer.getvalue()

    # ─── Page 1: Cover ────────────────────────────────────────────────────

    def _build_cover(self) -> list:
        s = self.styles
        elements = []
        
        logo_path = _get_logo_path()
        w = self.content_width
        
        firm_display = "Shree Siya"
        client_display = self.company_name or "Client Entity"
        
        # Beside Logo:
        # Line 1: Shree Siya
        # Line 2: Selected Client Company Name (below Shree Siya)
        # Line 3: Subtitle
        firm_p = Paragraph(firm_display, s["CoverFirmName"])
        client_p = Paragraph(client_display, s["CoverClientName"])
        subtitle_p = Paragraph("CFO FINANCIAL REPORT • Executive Performance Statement", s["CoverSubtitleNew"])
        
        logo_cell = ""
        if logo_path:
            try:
                logo_cell = RLImage(logo_path, width=32 * mm, height=32 * mm, kind='proportional')
            except Exception:
                logo_cell = ""

        if logo_cell:
            header_table_data = [[logo_cell, [firm_p, client_p, subtitle_p]]]
            header_table = Table(header_table_data, colWidths=[38 * mm, w - 38 * mm])
            header_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ]))
            elements.append(Spacer(1, 10 * mm))
            elements.append(header_table)
        else:
            elements.append(Spacer(1, 15 * mm))
            elements.append(firm_p)
            elements.append(client_p)
            elements.append(subtitle_p)

        elements.append(Spacer(1, 8 * mm))

        # Sleek, subtle accent divider rule (Navy 1.5pt solid)
        divider_rule = Table([[""]], colWidths=[w], rowHeights=[1.5 * mm])
        divider_rule.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), INK),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        elements.append(divider_rule)
        elements.append(Spacer(1, 12 * mm))

        # Structured Metadata Card Table
        meta_rows = [
            ["Accounting Firm", firm_display],
            ["Client Entity Name", client_display],
            ["Financial Period", self.period_label],
            ["Report Scope", "Comprehensive CFO Financial Statement"],
            ["Prepared For", "Executive Management / LLM CFO Analysis"],
            ["Generated Date", datetime.datetime.now().strftime('%d %B %Y, %H:%M')],
        ]
        
        if self.company_start_date:
            try:
                start_year = datetime.datetime.strptime(
                    str(self.company_start_date)[:10], "%Y-%m-%d"
                ).year
                meta_rows.insert(3, ["Books Beginning From", f"01-Apr-{start_year}"])
            except (ValueError, TypeError):
                pass
        
        card_data = []
        for label, val in meta_rows:
            card_data.append([
                Paragraph(label, s["CoverMetaLabel"]),
                Paragraph(val, s["CoverMetaValue"])
            ])
            
        card_table = Table(card_data, colWidths=[w * 0.35, w * 0.65])
        card_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), CANVAS_SOFT),
            ('GRID', (0, 0), (-1, -1), 0.5, HAIRLINE),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('LINEBEFORE', (0, 0), (0, -1), 3, INK),
        ]))
        
        elements.append(card_table)
        elements.append(Spacer(1, 20 * mm))

        # Subtle Footer Disclaimer
        elements.append(Paragraph(
            "This financial report is auto-generated from Tally accounting data synced to CFO Lens. "
            "It provides structured financial aggregates suitable for executive review, statutory verification, "
            "and automated AI/LLM financial analysis.",
            s["Disclaimer"]
        ))
        
        return elements

    # ─── Page 2: Executive Summary ────────────────────────────────────────

    def _build_executive_summary(self, data: Dict) -> list:
        s = self.styles
        elements = []
        elements.append(Paragraph("Executive Summary", s["SectionTitle"]))
        
        trading = data.get("trading", {})
        cash_flow = data.get("cash_flow", {})
        assets_liab = data.get("assets_liabilities", {})
        
        # Trading overview
        elements.append(Paragraph("Trading Overview", s["SubSection"]))
        gp_val = trading.get("gross_profit", 0)
        np_val = trading.get("net_profit", 0)
        gp_label = "Gross Profit" if gp_val >= 0 else "Gross Loss"
        np_label = "Net Profit" if np_val >= 0 else "Net Loss"

        trading_rows = [
            ["Net Sales", format_inr(trading.get("sales_accounts", 0))],
            ["Net Purchases", format_inr(trading.get("purchase_accounts", 0))],
            ["Direct Expenses", format_inr(trading.get("direct_expenses", 0))],
            ["Direct Incomes", format_inr(trading.get("direct_incomes", 0))],
            ["Opening Stock", format_inr(trading.get("opening_stock", 0))],
            ["Closing Stock", format_inr(trading.get("closing_stock", 0))],
            [gp_label, format_inr(gp_val)],
            ["Indirect Expenses", format_inr(trading.get("indirect_expenses", 0))],
            ["Indirect Incomes", format_inr(trading.get("indirect_incomes", 0))],
            [np_label, format_inr(np_val)],
        ]
        bold_indices_trading = [6, 9]  # Gross Profit, Net Profit
        
        elements.append(_make_table(
            headers=["Particulars", "Amount (₹)"],
            rows=trading_rows,
            col_widths=[self.content_width * 0.55, self.content_width * 0.45],
            bold_rows=bold_indices_trading,
            styles_obj=s,
        ))
        elements.append(Spacer(1, 4 * mm))
        
        # Cash Flow overview
        elements.append(Paragraph("Cash Flow Overview", s["SubSection"]))
        cf_rows = [
            ["Cash Inflow", format_inr(cash_flow.get("inflow", 0))],
            ["Cash Outflow", format_inr(cash_flow.get("outflow", 0))],
            ["Net Cash Flow", format_inr(cash_flow.get("net_flow", 0))],
        ]
        elements.append(_make_table(
            headers=["Flow Type", "Amount (₹)"],
            rows=cf_rows,
            col_widths=[self.content_width * 0.55, self.content_width * 0.45],
            bold_rows=[2],
            styles_obj=s,
        ))
        elements.append(Spacer(1, 4 * mm))
        
        # Balance overview
        elements.append(Paragraph("Assets & Liabilities Snapshot", s["SubSection"]))
        al_rows = [
            ["Current Assets", format_inr(assets_liab.get("current_assets", 0))],
            ["Current Liabilities", format_inr(abs(assets_liab.get("current_liabilities", 0)))],
            ["Cash-in-Hand", format_inr(assets_liab.get("cash_in_hand", 0))],
            ["Bank Accounts", format_inr(assets_liab.get("bank_accounts", 0))],
            ["Sundry Debtors", format_inr(assets_liab.get("sundry_debtors", 0))],
            ["Sundry Creditors", format_inr(abs(assets_liab.get("sundry_creditors", 0)))],
        ]
        elements.append(_make_table(
            headers=["Item", "Closing Balance (₹)"],
            rows=al_rows,
            col_widths=[self.content_width * 0.55, self.content_width * 0.45],
            styles_obj=s,
        ))
        
        return elements

    # ─── Page 3: Profit & Loss Statement ──────────────────────────────────

    def _build_profit_loss(self, data: Dict) -> list:
        s = self.styles
        elements = []
        elements.append(Paragraph("Profit & Loss Statement", s["SectionTitle"]))
        elements.append(Paragraph(
            f"{_format_date(self.from_date)} to {_format_date(self.to_date)}",
            s["CoverMeta"]
        ))
        elements.append(Spacer(1, 3 * mm))
        
        pl = data.get("profit_loss", {})
        if not pl:
            elements.append(Paragraph("No Profit & Loss data available.", s["BodyText2"]))
            return elements
        
        rows = []
        bold_rows = []
        row_idx = 0
        
        # Helper to add a P&L section
        def add_section(section_data, label_override=None):
            nonlocal row_idx
            if not section_data:
                return
            
            name = label_override or section_data.get("name", "")
            total = section_data.get("total_value", 0)
            entries = section_data.get("entries", [])
            
            # Section header
            rows.append([name, format_inr(total)])
            bold_rows.append(row_idx)
            row_idx += 1
            
            # Child entries
            for entry in entries:
                entry_name = entry.get("name", "")
                entry_val = entry.get("closing_balance", 0)
                prefix = "  ▸ " if entry.get("is_group") else "    "
                rows.append([f"{prefix}{entry_name}", format_inr(entry_val)])
                row_idx += 1
        
        add_section(pl.get("opening_stock"), "Opening Stock")
        add_section(pl.get("sales_accounts"), "Sales Accounts")
        add_section(pl.get("purchase_accounts"), "Purchase Accounts")
        add_section(pl.get("closing_stock"), "Closing Stock")
        
        # Gross Profit line
        gp_val = pl.get("gross_profit", 0)
        np_val = pl.get("net_profit", 0)
        gp_label = "GROSS PROFIT" if gp_val >= 0 else "GROSS LOSS"
        np_label = "NET PROFIT" if np_val >= 0 else "NET LOSS"

        rows.append([gp_label, format_inr(gp_val)])
        bold_rows.append(row_idx)
        row_idx += 1
        
        add_section(pl.get("direct_expenses"), "Direct Expenses")
        add_section(pl.get("direct_incomes"), "Direct Incomes")
        add_section(pl.get("indirect_expenses"), "Indirect Expenses")
        add_section(pl.get("indirect_incomes"), "Indirect Incomes")
        
        # Net Profit line
        rows.append([np_label, format_inr(np_val)])
        bold_rows.append(row_idx)
        
        elements.append(_make_table(
            headers=["Particulars", "Amount (₹)"],
            rows=rows,
            col_widths=[self.content_width * 0.6, self.content_width * 0.4],
            bold_rows=bold_rows,
            styles_obj=s,
        ))
        
        return elements

    # ─── Page 4: Balance Sheet ────────────────────────────────────────────

    def _build_balance_sheet(self, data: Dict) -> list:
        s = self.styles
        elements = []
        elements.append(Paragraph("Balance Sheet", s["SectionTitle"]))
        elements.append(Paragraph(
            f"As at {_format_date(self.to_date)}",
            s["CoverMeta"]
        ))
        elements.append(Spacer(1, 3 * mm))
        
        bs = data.get("balance_sheet", {})
        if not bs:
            elements.append(Paragraph("No Balance Sheet data available.", s["BodyText2"]))
            return elements
        
        # LIABILITIES
        elements.append(Paragraph("Liabilities", s["SubSection"]))
        liab_rows = []
        liab_bold = []
        row_idx = 0
        
        for group in (bs.get("liabilities") or []):
            liab_rows.append([group.get("name", ""), format_inr(group.get("total_value", 0))])
            liab_bold.append(row_idx)
            row_idx += 1
            for entry in (group.get("entries") or []):
                prefix = "  ▸ " if entry.get("is_group") else "    "
                liab_rows.append([
                    f"{prefix}{entry.get('name', '')}",
                    format_inr(entry.get("closing_balance", 0))
                ])
                row_idx += 1
        
        # P&L Account
        pl_details = bs.get("pl_details", {})
        pl_closing = pl_details.get("closing_balance", 0) if pl_details else 0
        if pl_details and pl_closing >= 0:
            liab_rows.append(["Profit & Loss A/c", format_inr(pl_closing)])
            liab_bold.append(row_idx)
            row_idx += 1
            liab_rows.append(["    Opening Balance", format_inr(pl_details.get("opening_balance", 0))])
            row_idx += 1
            liab_rows.append(["    Current Period P&L", format_inr(pl_details.get("current_period", 0))])
            row_idx += 1
            liab_rows.append(["    Less: Transferred", format_inr(pl_details.get("less_transferred", 0))])
            row_idx += 1
        
        # Total Liabilities
        liab_rows.append(["TOTAL LIABILITIES", format_inr(bs.get("total_liabilities", 0))])
        liab_bold.append(row_idx)
        
        elements.append(_make_table(
            headers=["Liabilities", "Amount (₹)"],
            rows=liab_rows,
            col_widths=[self.content_width * 0.6, self.content_width * 0.4],
            bold_rows=liab_bold,
            styles_obj=s,
        ))
        elements.append(Spacer(1, 4 * mm))
        
        # ASSETS
        elements.append(Paragraph("Assets", s["SubSection"]))
        asset_rows = []
        asset_bold = []
        row_idx = 0
        
        for group in (bs.get("assets") or []):
            asset_rows.append([group.get("name", ""), format_inr(group.get("total_value", 0))])
            asset_bold.append(row_idx)
            row_idx += 1
            for entry in (group.get("entries") or []):
                prefix = "  ▸ " if entry.get("is_group") else "    "
                asset_rows.append([
                    f"{prefix}{entry.get('name', '')}",
                    format_inr(entry.get("closing_balance", 0))
                ])
                row_idx += 1
        
        if pl_details and pl_closing < 0:
            asset_rows.append(["Profit & Loss A/c", format_inr(abs(pl_closing))])
            asset_bold.append(row_idx)
            row_idx += 1
            asset_rows.append(["    Opening Balance", format_inr(pl_details.get("opening_balance", 0))])
            row_idx += 1
            asset_rows.append(["    Current Period P&L", format_inr(pl_details.get("current_period", 0))])
            row_idx += 1
            asset_rows.append(["    Less: Transferred", format_inr(pl_details.get("less_transferred", 0))])
            row_idx += 1
        
        # Total Assets
        asset_rows.append(["TOTAL ASSETS", format_inr(bs.get("total_assets", 0))])
        asset_bold.append(row_idx)
        
        elements.append(_make_table(
            headers=["Assets", "Amount (₹)"],
            rows=asset_rows,
            col_widths=[self.content_width * 0.6, self.content_width * 0.4],
            bold_rows=asset_bold,
            styles_obj=s,
        ))
        
        return elements

    # ─── Page 5: Cash Flow Breakdown ──────────────────────────────────────

    def _build_cash_flow(self, data: Dict) -> list:
        s = self.styles
        elements = []
        elements.append(Paragraph("Cash Flow Breakdown", s["SectionTitle"]))
        elements.append(Paragraph(
            f"{_format_date(self.from_date)} to {_format_date(self.to_date)}",
            s["CoverMeta"]
        ))
        elements.append(Spacer(1, 3 * mm))
        
        cf_breakdown = data.get("cash_flow_breakdown", [])
        if not cf_breakdown:
            elements.append(Paragraph("No Cash Flow breakdown data available.", s["BodyText2"]))
            return elements
        
        rows = []
        total_inflow = 0
        total_outflow = 0
        total_net = 0
        
        for entry in cf_breakdown:
            name = entry.get("name", "") if isinstance(entry, dict) else getattr(entry, "name", "")
            inflow = entry.get("inflow", 0) if isinstance(entry, dict) else getattr(entry, "inflow", 0)
            outflow = entry.get("outflow", 0) if isinstance(entry, dict) else getattr(entry, "outflow", 0)
            net_flow = entry.get("net_flow", 0) if isinstance(entry, dict) else getattr(entry, "net_flow", 0)
            
            total_inflow += inflow
            total_outflow += outflow
            total_net += net_flow
            
            rows.append([name, format_inr(inflow), format_inr(outflow), format_inr(net_flow)])
        
        # Total row
        rows.append(["TOTAL", format_inr(total_inflow), format_inr(total_outflow), format_inr(total_net)])
        bold_rows = [len(rows) - 1]
        
        w = self.content_width
        elements.append(_make_table(
            headers=["Group", "Inflow (₹)", "Outflow (₹)", "Net Flow (₹)"],
            rows=rows,
            col_widths=[w * 0.34, w * 0.22, w * 0.22, w * 0.22],
            bold_rows=bold_rows,
            styles_obj=s,
        ))
        
        return elements

    # ─── Page 6: Monthly Trends ───────────────────────────────────────────

    def _build_monthly_trends(self, data: Dict) -> list:
        s = self.styles
        elements = []
        elements.append(Paragraph("Monthly Trends", s["SectionTitle"]))
        elements.append(Spacer(1, 3 * mm))
        
        trends = data.get("trends", [])
        cf_monthly = data.get("cash_flow_monthly", [])
        
        if not trends and not cf_monthly:
            elements.append(Paragraph("No monthly trend data available.", s["BodyText2"]))
            return elements
        
        # Build a month-keyed lookup for cash flow monthly
        cf_map = {}
        for entry in cf_monthly:
            month_key = entry.get("month", "") if isinstance(entry, dict) else getattr(entry, "month", "")
            cf_map[month_key] = entry
        
        rows = []
        total_sales = total_purchase = total_inflow = total_outflow = total_net = 0
        
        months_short = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        
        for t in trends:
            month_key = t.get("month", "") if isinstance(t, dict) else getattr(t, "month", "")
            sales = t.get("sales", 0) if isinstance(t, dict) else getattr(t, "sales", 0)
            purchase = t.get("purchase", 0) if isinstance(t, dict) else getattr(t, "purchase", 0)
            
            # Month label
            parts = month_key.split("-")
            if len(parts) == 2:
                m_idx = int(parts[1]) - 1
                month_label = f"{months_short[m_idx]} {parts[0]}"
            else:
                month_label = month_key
            
            # Cash flow for this month
            cf = cf_map.get(month_key, {})
            inflow = cf.get("inflow", 0) if isinstance(cf, dict) else getattr(cf, "inflow", 0)
            outflow = cf.get("outflow", 0) if isinstance(cf, dict) else getattr(cf, "outflow", 0)
            net = cf.get("net", 0) if isinstance(cf, dict) else getattr(cf, "net", 0)
            
            total_sales += sales
            total_purchase += purchase
            total_inflow += inflow
            total_outflow += outflow
            total_net += net
            
            rows.append([
                month_label,
                format_inr(sales, 0),
                format_inr(purchase, 0),
                format_inr(inflow, 0),
                format_inr(outflow, 0),
                format_inr(net, 0),
            ])
        
        # Total row
        rows.append([
            "TOTAL",
            format_inr(total_sales, 0),
            format_inr(total_purchase, 0),
            format_inr(total_inflow, 0),
            format_inr(total_outflow, 0),
            format_inr(total_net, 0),
        ])
        
        w = self.content_width
        elements.append(_make_table(
            headers=["Month", "Sales (₹)", "Purchases (₹)", "Cash In (₹)", "Cash Out (₹)", "Net Cash (₹)"],
            rows=rows,
            col_widths=[w * 0.16, w * 0.168, w * 0.168, w * 0.168, w * 0.168, w * 0.168],
            bold_rows=[len(rows) - 1],
            styles_obj=s,
        ))
        
        return elements

    # ─── Page 7: Financial Ratios ─────────────────────────────────────────

    def _build_ratios(self, data: Dict) -> list:
        s = self.styles
        elements = []
        elements.append(Paragraph("Financial Ratios", s["SectionTitle"]))
        elements.append(Spacer(1, 3 * mm))
        
        ratios = data.get("ratios", {})
        if not ratios:
            elements.append(Paragraph("No ratio data available.", s["BodyText2"]))
            return elements
        
        rows = [
            ["Current Ratio", f"{ratios.get('current_ratio', '—')} : 1"],
            ["Quick Ratio", f"{ratios.get('quick_ratio', '—')} : 1" if ratios.get("quick_ratio") is not None else "—"],
            ["Debt/Equity Ratio", str(ratios.get("debt_equity_ratio", "—"))],
            ["Inventory Turnover", f"{ratios.get('inventory_turnover', '—')}x"],
            ["Receivable Days", f"{ratios.get('receivable_days', '—')} days"],
        ]
        
        elements.append(_make_table(
            headers=["Ratio", "Value"],
            rows=rows,
            col_widths=[self.content_width * 0.55, self.content_width * 0.45],
            right_align_cols=[1],
            styles_obj=s,
        ))
        
        return elements


# ═══════════════════════════════════════════════════════════════════════════════
# COMPARE MODE PDF GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════

class CompareReportGenerator:
    """Generates a comparison report with Period A vs Period B side-by-side."""

    def __init__(self, company_name: str,
                 from_date_a: str, to_date_a: str,
                 from_date_b: str, to_date_b: str,
                 company_start_date: str = None):
        self.company_name = company_name
        self.from_a, self.to_a = from_date_a, to_date_a
        self.from_b, self.to_b = from_date_b, to_date_b
        self.company_start_date = company_start_date
        self.label_a = _fy_label(from_date_a, to_date_a)
        self.label_b = _fy_label(from_date_b, to_date_b)
        self.period_label = f"{self.label_a} vs {self.label_b}"
        self.styles = _build_styles()
        self.page_width, self.page_height = A4
        self.content_width = self.page_width - 30 * mm

    def _variance(self, val_a: float, val_b: float) -> str:
        """Calculate variance string."""
        if val_b == 0 or val_b is None:
            if val_a == 0 or val_a is None:
                return "—"
            return "New"
        diff = val_a - val_b
        pct = (diff / abs(val_b)) * 100
        sign = "+" if diff >= 0 else ""
        return f"{sign}{pct:.1f}%"

    def generate(self, data_a: Dict, data_b: Dict) -> bytes:
        """Generate comparison PDF."""
        buffer = io.BytesIO()
        
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            leftMargin=15 * mm, rightMargin=15 * mm,
            topMargin=20 * mm, bottomMargin=18 * mm,
        )

        elements = []
        
        # Cover
        elements.extend(self._build_cover())
        elements.append(PageBreak())
        
        # Executive Summary comparison
        elements.extend(self._build_exec_compare(data_a, data_b))
        elements.append(PageBreak())
        
        # P&L comparison
        elements.extend(self._build_pl_compare(data_a, data_b))
        elements.append(PageBreak())
        
        # Balance Sheet comparison
        elements.extend(self._build_bs_compare(data_a, data_b))
        elements.append(PageBreak())
        
        # Cash Flow comparison
        elements.extend(self._build_cf_compare(data_a, data_b))
        elements.append(PageBreak())
        
        # Ratios comparison
        elements.extend(self._build_ratios_compare(data_a, data_b))

        company_name = self.company_name
        period_label = self.period_label
        doc.build(
            elements,
            onFirstPage=lambda c, d: None,
            onLaterPages=lambda c, d: _header_footer(c, d, company_name, period_label),
        )

        return buffer.getvalue()

    def _build_cover(self) -> list:
        s = self.styles
        elements = []
        
        logo_path = _get_logo_path()
        w = self.content_width
        
        firm_display = "Shree Siya"
        client_display = self.company_name or "Client Entity"
        
        firm_p = Paragraph(firm_display, s["CoverFirmName"])
        client_p = Paragraph(client_display, s["CoverClientName"])
        subtitle_p = Paragraph("COMPARATIVE CFO FINANCIAL STATEMENT • Side-by-Side Variance Analysis", s["CoverSubtitleNew"])
        
        logo_cell = ""
        if logo_path:
            try:
                logo_cell = RLImage(logo_path, width=32 * mm, height=32 * mm, kind='proportional')
            except Exception:
                logo_cell = ""

        if logo_cell:
            header_table_data = [[logo_cell, [firm_p, client_p, subtitle_p]]]
            header_table = Table(header_table_data, colWidths=[38 * mm, w - 38 * mm])
            header_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ]))
            elements.append(Spacer(1, 10 * mm))
            elements.append(header_table)
        else:
            elements.append(Spacer(1, 15 * mm))
            elements.append(firm_p)
            elements.append(client_p)
            elements.append(subtitle_p)

        elements.append(Spacer(1, 8 * mm))

        divider_rule = Table([[""]], colWidths=[w], rowHeights=[1.5 * mm])
        divider_rule.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), INK),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        elements.append(divider_rule)
        elements.append(Spacer(1, 12 * mm))

        meta_rows = [
            ["Accounting Firm", firm_display],
            ["Client Entity Name", client_display],
            ["Period A (Current)", f"{_format_date(self.from_a)} to {_format_date(self.to_a)}"],
            ["Period B (Comparison)", f"{_format_date(self.from_b)} to {_format_date(self.to_b)}"],
            ["Report Scope", "Comparative CFO Variance Statement"],
            ["Prepared For", "Executive Management / LLM CFO Analysis"],
            ["Generated Date", datetime.datetime.now().strftime('%d %B %Y, %H:%M')],
        ]
        
        card_data = []
        for label, val in meta_rows:
            card_data.append([
                Paragraph(label, s["CoverMetaLabel"]),
                Paragraph(val, s["CoverMetaValue"])
            ])
            
        card_table = Table(card_data, colWidths=[w * 0.35, w * 0.65])
        card_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), CANVAS_SOFT),
            ('GRID', (0, 0), (-1, -1), 0.5, HAIRLINE),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('LINEBEFORE', (0, 0), (0, -1), 3, INK),
        ]))
        
        elements.append(card_table)
        elements.append(Spacer(1, 20 * mm))

        elements.append(Paragraph(
            "This comparative financial report is auto-generated from Tally accounting data synced to CFO Lens. "
            "It provides structured side-by-side financial metrics suitable for variance detection and AI/LLM analysis.",
            s["Disclaimer"]
        ))
        
        return elements

    def _compare_table(self, title: str, items: List[tuple], headers=None) -> list:
        """Build a comparison table. items = [(label, val_a, val_b), ...]"""
        s = self.styles
        elements = []
        elements.append(Paragraph(title, s["SubSection"]))
        
        if not headers:
            headers = ["Particulars", self.label_a + " (₹)", self.label_b + " (₹)", "Variance"]
        
        rows = []
        bold_rows = []
        for idx, item in enumerate(items):
            if len(item) == 4:
                label, val_a, val_b, is_bold = item
            else:
                label, val_a, val_b = item
                is_bold = False
            
            if is_bold:
                bold_rows.append(idx)
            
            var_str = self._variance(val_a, val_b) if isinstance(val_a, (int, float)) else "—"
            
            rows.append([
                label,
                format_inr(val_a) if isinstance(val_a, (int, float)) else str(val_a),
                format_inr(val_b) if isinstance(val_b, (int, float)) else str(val_b),
                var_str,
            ])
        
        w = self.content_width
        elements.append(_make_table(
            headers=headers,
            rows=rows,
            col_widths=[w * 0.34, w * 0.22, w * 0.22, w * 0.22],
            bold_rows=bold_rows,
            styles_obj=s,
        ))
        return elements

    def _build_exec_compare(self, data_a: Dict, data_b: Dict) -> list:
        s = self.styles
        elements = [Paragraph("Executive Summary — Comparison", s["SectionTitle"])]
        
        ta = data_a.get("trading", {})
        tb = data_b.get("trading", {})
        
        gp_val_a = ta.get("gross_profit", 0)
        np_val_a = ta.get("net_profit", 0)
        gp_label = "Gross Profit" if gp_val_a >= 0 else "Gross Loss"
        np_label = "Net Profit" if np_val_a >= 0 else "Net Loss"

        elements.extend(self._compare_table("Trading Overview", [
            ("Net Sales", ta.get("sales_accounts", 0), tb.get("sales_accounts", 0)),
            ("Net Purchases", ta.get("purchase_accounts", 0), tb.get("purchase_accounts", 0)),
            ("Opening Stock", ta.get("opening_stock", 0), tb.get("opening_stock", 0)),
            ("Closing Stock", ta.get("closing_stock", 0), tb.get("closing_stock", 0)),
            (gp_label, ta.get("gross_profit", 0), tb.get("gross_profit", 0), True),
            ("Indirect Expenses", ta.get("indirect_expenses", 0), tb.get("indirect_expenses", 0)),
            ("Indirect Incomes", ta.get("indirect_incomes", 0), tb.get("indirect_incomes", 0)),
            (np_label, ta.get("net_profit", 0), tb.get("net_profit", 0), True),
        ]))
        elements.append(Spacer(1, 4 * mm))
        
        ca = data_a.get("cash_flow", {})
        cb = data_b.get("cash_flow", {})
        elements.extend(self._compare_table("Cash Flow", [
            ("Cash Inflow", ca.get("inflow", 0), cb.get("inflow", 0)),
            ("Cash Outflow", ca.get("outflow", 0), cb.get("outflow", 0)),
            ("Net Cash Flow", ca.get("net_flow", 0), cb.get("net_flow", 0), True),
        ]))
        elements.append(Spacer(1, 4 * mm))
        
        aa = data_a.get("assets_liabilities", {})
        ab = data_b.get("assets_liabilities", {})
        elements.extend(self._compare_table("Assets & Liabilities", [
            ("Current Assets", aa.get("current_assets", 0), ab.get("current_assets", 0)),
            ("Current Liabilities", abs(aa.get("current_liabilities", 0)), abs(ab.get("current_liabilities", 0))),
            ("Cash-in-Hand", aa.get("cash_in_hand", 0), ab.get("cash_in_hand", 0)),
            ("Bank Accounts", aa.get("bank_accounts", 0), ab.get("bank_accounts", 0)),
            ("Sundry Debtors", aa.get("sundry_debtors", 0), ab.get("sundry_debtors", 0)),
            ("Sundry Creditors", abs(aa.get("sundry_creditors", 0)), abs(ab.get("sundry_creditors", 0))),
        ]))
        
        return elements

    def _build_pl_compare(self, data_a: Dict, data_b: Dict) -> list:
        s = self.styles
        elements = [Paragraph("Profit & Loss — Comparison", s["SectionTitle"])]
        
        pla = data_a.get("profit_loss", {})
        plb = data_b.get("profit_loss", {})
        
        if not pla:
            elements.append(Paragraph("No P&L data available.", s["BodyText2"]))
            return elements
        
        sections = ["opening_stock", "sales_accounts", "purchase_accounts", "closing_stock",
                     "direct_expenses", "direct_incomes", "indirect_expenses", "indirect_incomes"]
        
        items = []
        for section_key in sections:
            sec_a = pla.get(section_key, {})
            sec_b = plb.get(section_key, {}) if plb else {}
            
            name = sec_a.get("name", section_key.replace("_", " ").title())
            val_a = sec_a.get("total_value", 0)
            val_b = sec_b.get("total_value", 0) if sec_b else 0
            items.append((name, val_a, val_b, True))
            
            # Add gross profit after closing stock
            if section_key == "closing_stock":
                gp_val_a = pla.get("gross_profit", 0)
                gp_label = "GROSS PROFIT" if gp_val_a >= 0 else "GROSS LOSS"
                items.append((gp_label, gp_val_a,
                              plb.get("gross_profit", 0) if plb else 0, True))
        
        np_val_a = pla.get("net_profit", 0)
        np_label = "NET PROFIT" if np_val_a >= 0 else "NET LOSS"
        items.append((np_label, np_val_a,
                       plb.get("net_profit", 0) if plb else 0, True))
        
        elements.extend(self._compare_table("Profit & Loss Statement", items))
        return elements

    def _build_bs_compare(self, data_a: Dict, data_b: Dict) -> list:
        s = self.styles
        elements = [Paragraph("Balance Sheet — Comparison", s["SectionTitle"])]
        
        bsa = data_a.get("balance_sheet", {})
        bsb = data_b.get("balance_sheet", {})
        
        if not bsa:
            elements.append(Paragraph("No Balance Sheet data available.", s["BodyText2"]))
            return elements
        
        # Liabilities comparison
        items = []
        liab_a = {g.get("name"): g.get("total_value", 0) for g in (bsa.get("liabilities") or [])}
        liab_b = {g.get("name"): g.get("total_value", 0) for g in (bsb.get("liabilities") or [])}
        all_liab_names = list(dict.fromkeys(list(liab_a.keys()) + list(liab_b.keys())))
        
        for name in all_liab_names:
            items.append((name, liab_a.get(name, 0), liab_b.get(name, 0)))
        
        pl_a = bsa.get("pl_details", {}).get("closing_balance", 0)
        pl_b = bsb.get("pl_details", {}).get("closing_balance", 0) if bsb else 0
        
        pl_a_liab = pl_a if pl_a >= 0 else 0
        pl_b_liab = pl_b if pl_b >= 0 else 0
        items.append(("Profit & Loss A/c", pl_a_liab, pl_b_liab))
        
        items.append(("TOTAL LIABILITIES", bsa.get("total_liabilities", 0),
                       bsb.get("total_liabilities", 0) if bsb else 0, True))
        
        elements.extend(self._compare_table("Liabilities", items))
        elements.append(Spacer(1, 4 * mm))
        
        # Assets comparison
        items = []
        asset_a = {g.get("name"): g.get("total_value", 0) for g in (bsa.get("assets") or [])}
        asset_b = {g.get("name"): g.get("total_value", 0) for g in (bsb.get("assets") or [])}
        all_asset_names = list(dict.fromkeys(list(asset_a.keys()) + list(asset_b.keys())))
        
        for name in all_asset_names:
            items.append((name, asset_a.get(name, 0), asset_b.get(name, 0)))
            
        pl_a_asset = abs(pl_a) if pl_a < 0 else 0
        pl_b_asset = abs(pl_b) if pl_b < 0 else 0
        items.append(("Profit & Loss A/c", pl_a_asset, pl_b_asset))
        
        items.append(("TOTAL ASSETS", bsa.get("total_assets", 0),
                       bsb.get("total_assets", 0) if bsb else 0, True))
        
        elements.extend(self._compare_table("Assets", items))
        return elements

    def _build_cf_compare(self, data_a: Dict, data_b: Dict) -> list:
        s = self.styles
        elements = [Paragraph("Cash Flow — Comparison", s["SectionTitle"])]
        
        cf_a = data_a.get("cash_flow_breakdown", [])
        cf_b = data_b.get("cash_flow_breakdown", [])
        
        if not cf_a:
            elements.append(Paragraph("No Cash Flow data available.", s["BodyText2"]))
            return elements
        
        # Net flow comparison by group
        map_a = {}
        for e in cf_a:
            name = e.get("name", "") if isinstance(e, dict) else getattr(e, "name", "")
            nf = e.get("net_flow", 0) if isinstance(e, dict) else getattr(e, "net_flow", 0)
            map_a[name] = nf
        
        map_b = {}
        for e in cf_b:
            name = e.get("name", "") if isinstance(e, dict) else getattr(e, "name", "")
            nf = e.get("net_flow", 0) if isinstance(e, dict) else getattr(e, "net_flow", 0)
            map_b[name] = nf
        
        all_names = list(dict.fromkeys(list(map_a.keys()) + list(map_b.keys())))
        items = [(name, map_a.get(name, 0), map_b.get(name, 0)) for name in all_names]
        
        total_a = sum(map_a.values())
        total_b = sum(map_b.values())
        items.append(("TOTAL NET FLOW", total_a, total_b, True))
        
        elements.extend(self._compare_table(
            "Cash Flow by Group (Net Flow)",
            items,
            headers=["Group", f"{self.label_a} Net (₹)", f"{self.label_b} Net (₹)", "Variance"]
        ))
        return elements

    def _build_ratios_compare(self, data_a: Dict, data_b: Dict) -> list:
        s = self.styles
        elements = [Paragraph("Financial Ratios — Comparison", s["SectionTitle"])]
        
        ra = data_a.get("ratios", {})
        rb = data_b.get("ratios", {})
        
        if not ra:
            elements.append(Paragraph("No ratio data available.", s["BodyText2"]))
            return elements
        
        def _rv(r, key):
            v = r.get(key, 0)
            if isinstance(v, str):
                return v
            return v if v is not None else 0
        
        items = [
            ("Current Ratio", f"{_rv(ra, 'current_ratio')} : 1", f"{_rv(rb, 'current_ratio')} : 1"),
            ("Quick Ratio",
             f"{_rv(ra, 'quick_ratio')} : 1" if ra.get("quick_ratio") is not None else "—",
             f"{_rv(rb, 'quick_ratio')} : 1" if rb.get("quick_ratio") is not None else "—"),
            ("Debt/Equity Ratio", str(_rv(ra, "debt_equity_ratio")), str(_rv(rb, "debt_equity_ratio"))),
            ("Inventory Turnover", f"{_rv(ra, 'inventory_turnover')}x", f"{_rv(rb, 'inventory_turnover')}x"),
            ("Receivable Days", f"{_rv(ra, 'receivable_days')} days", f"{_rv(rb, 'receivable_days')} days"),
        ]
        
        elements.extend(self._compare_table(
            "Key Ratios",
            items,
            headers=["Ratio", self.label_a, self.label_b, "Variance"]
        ))
        return elements
