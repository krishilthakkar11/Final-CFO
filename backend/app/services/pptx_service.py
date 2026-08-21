"""
PowerPoint (.pptx) Presentation Generator for CFO Lens AI.
Builds professional 16:9 widescreen slide decks with KPI cards and embedded user images.
"""
import io
import os
import re
import datetime
from typing import List, Dict, Any, Optional

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# Visual Design Palette
COLOR_BG_DARK = RGBColor(15, 23, 42)      # Slate 900
COLOR_BG_CARD = RGBColor(30, 41, 59)      # Slate 800
COLOR_PRIMARY = RGBColor(14, 165, 233)    # Sky 500
COLOR_ACCENT = RGBColor(245, 158, 11)     # Amber 500
COLOR_SUCCESS = RGBColor(16, 185, 129)    # Emerald 500
COLOR_TEXT_WHITE = RGBColor(248, 250, 252)# Slate 50
COLOR_TEXT_MUTED = RGBColor(148, 163, 184)# Slate 400
COLOR_CARD_BORDER = RGBColor(51, 65, 85)  # Slate 700


def build_presentation_from_markdown(
    company_name: str = "",
    markdown_content: str = "",
    title: str = "Presentation Deck",
    date_str: str | None = None,
    image_paths: Optional[List[str]] = None,
) -> bytes:
    """
    Parses structured slide markdown and builds a 16:9 PowerPoint (.pptx) presentation.
    Embeds user-uploaded images if provided. General-purpose for any content topic.
    """
    prs = Presentation()
    # 16:9 Widescreen (13.33 x 7.5 inches)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_slide_layout = prs.slide_layouts[6]

    current_date = date_str or datetime.date.today().strftime('%d %B %Y')
    slides_data = _parse_markdown_to_slides(markdown_content, title)

    # Filter valid image paths
    valid_images = []
    if image_paths:
        for img in image_paths:
            if img and os.path.exists(img) and os.path.isfile(img):
                valid_images.append(img)

    # 1. Title Slide
    title_slide = prs.slides.add_slide(blank_slide_layout)
    _draw_background(title_slide, COLOR_BG_DARK)
    
    # Title decorative accent line
    line = title_slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(1.2), Inches(2.2), Inches(1.5), Inches(0.08)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = COLOR_PRIMARY
    line.line.fill.background()

    # Title text box
    tb = title_slide.shapes.add_textbox(Inches(1.2), Inches(2.5), Inches(10.8), Inches(2.8))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p_title = tf.paragraphs[0]
    p_title.text = title if title and title != "Financial Performance Review" else "Executive Presentation Deck"
    p_title.font.name = "Calibri"
    p_title.font.size = Pt(38)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_TEXT_WHITE

    p_sub = tf.add_paragraph()
    p_sub.text = f"Prepared on {current_date}" if (not company_name or company_name == "Client Company") else f"Presentation for {company_name}"
    p_sub.font.name = "Calibri"
    p_sub.font.size = Pt(20)
    p_sub.font.color.rgb = COLOR_PRIMARY
    p_sub.space_before = Pt(14)

    p_date = tf.add_paragraph()
    p_date.text = "Confidential & Proprietary"
    p_date.font.name = "Calibri"
    p_date.font.size = Pt(13)
    p_date.font.color.rgb = COLOR_TEXT_MUTED
    p_date.space_before = Pt(10)

    # 2. Content Slides
    num_content_slides = len(slides_data)
    for idx, slide_info in enumerate(slides_data):
        slide = prs.slides.add_slide(blank_slide_layout)
        _draw_background(slide, COLOR_BG_DARK)
        
        # Distribute valid images across content slides (Slide 1 -> Image 1, Slide 2 -> Image 2...)
        assigned_img = None
        if valid_images:
            assigned_img = valid_images[idx % len(valid_images)]

        _create_content_slide(slide, company_name, slide_info, assigned_img)

    buffer = io.BytesIO()
    prs.save(buffer)
    pptx_bytes = buffer.getvalue()
    buffer.close()
    return pptx_bytes


def _draw_background(slide, color: RGBColor):
    bg_shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5)
    )
    bg_shape.fill.solid()
    bg_shape.fill.fore_color.rgb = color
    bg_shape.line.fill.background()


def _create_content_slide(slide, company_name: str, slide_info: Dict[str, Any], assigned_img: Optional[str] = None):
    slide_title = slide_info.get("title", "Overview")
    bullets = slide_info.get("bullets", [])
    metrics = slide_info.get("metrics", [])

    # Header Bar
    header_box = slide.shapes.add_textbox(Inches(0.9), Inches(0.6), Inches(11.5), Inches(1.1))
    htf = header_box.text_frame
    htf.word_wrap = True
    htf.margin_left = htf.margin_top = htf.margin_right = htf.margin_bottom = 0

    p_eyebrow = htf.paragraphs[0]
    p_eyebrow.text = "PRESENTATION BRIEFING" if (not company_name or company_name == "Client Company") else f"{company_name.upper()}  •  PRESENTATION"
    p_eyebrow.font.name = "Calibri"
    p_eyebrow.font.size = Pt(10)
    p_eyebrow.font.bold = True
    p_eyebrow.font.color.rgb = COLOR_PRIMARY

    p_htitle = htf.add_paragraph()
    p_htitle.text = slide_title
    p_htitle.font.name = "Calibri"
    p_htitle.font.size = Pt(24)
    p_htitle.font.bold = True
    p_htitle.font.color.rgb = COLOR_TEXT_WHITE
    p_htitle.space_before = Pt(4)

    # Accent divider
    div = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(1.75), Inches(11.533), Inches(0.02)
    )
    div.fill.solid()
    div.fill.fore_color.rgb = COLOR_CARD_BORDER
    div.line.fill.background()

    has_side_content = bool(metrics) or bool(assigned_img)
    content_width = Inches(6.8) if has_side_content else Inches(11.5)

    # Bullets Container Card
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(0.9), Inches(2.0), content_width, Inches(4.8)
    )
    card.fill.solid()
    card.fill.fore_color.rgb = COLOR_BG_CARD
    card.line.color.rgb = COLOR_CARD_BORDER
    card.line.width = Pt(1)

    tb = slide.shapes.add_textbox(Inches(1.2), Inches(2.2), content_width - Inches(0.6), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True

    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = f"•  {b}"
        p.font.name = "Calibri"
        p.font.size = Pt(13.5)
        p.font.color.rgb = COLOR_TEXT_WHITE
        p.space_after = Pt(10)
        p.line_spacing = 1.2

    # Side Column (Right Side: Image and/or Metric Cards)
    if has_side_content:
        right_x = Inches(8.0)
        right_w = Inches(4.4)

        if assigned_img and os.path.exists(assigned_img):
            try:
                from PIL import Image as PILImage
                with PILImage.open(assigned_img) as pil_img:
                    orig_w, orig_h = pil_img.size
                
                max_box_w = 4.2  # inches
                max_box_h = 2.8 if metrics else 4.6  # inches

                aspect = orig_w / float(orig_h) if orig_h > 0 else 1.0
                if aspect > (max_box_w / max_box_h):
                    target_w = max_box_w
                    target_h = max_box_w / aspect
                else:
                    target_h = max_box_h
                    target_w = max_box_h * aspect

                # Outer card background container
                img_card = slide.shapes.add_shape(
                    MSO_SHAPE.ROUNDED_RECTANGLE,
                    right_x, Inches(2.0), right_w, Inches(max_box_h + 0.2)
                )
                img_card.fill.solid()
                img_card.fill.fore_color.rgb = COLOR_BG_CARD
                img_card.line.color.rgb = COLOR_CARD_BORDER

                # Add picture centered
                img_x = Inches(8.0 + (right_w.inches - target_w) / 2)
                img_y = Inches(2.1 + (max_box_h - target_h) / 2)

                slide.shapes.add_picture(
                    assigned_img,
                    img_x,
                    img_y,
                    width=Inches(target_w),
                    height=Inches(target_h)
                )

                # If there are also metrics, show 1 metric under the image
                if metrics:
                    m = metrics[0]
                    m_card = slide.shapes.add_shape(
                        MSO_SHAPE.ROUNDED_RECTANGLE,
                        right_x, Inches(5.2), right_w, Inches(1.6)
                    )
                    m_card.fill.solid()
                    m_card.fill.fore_color.rgb = COLOR_BG_CARD
                    m_card.line.color.rgb = COLOR_PRIMARY
                    m_card.line.width = Pt(1.5)

                    mtb = slide.shapes.add_textbox(right_x + Inches(0.25), Inches(5.35), right_w - Inches(0.5), Inches(1.3))
                    mtf = mtb.text_frame
                    mtf.word_wrap = True

                    p_val = mtf.paragraphs[0]
                    p_val.text = m.get("value", "")
                    p_val.font.name = "Calibri"
                    p_val.font.size = Pt(20)
                    p_val.font.bold = True
                    p_val.font.color.rgb = COLOR_ACCENT

                    p_lbl = mtf.add_paragraph()
                    p_lbl.text = m.get("label", "")
                    p_lbl.font.name = "Calibri"
                    p_lbl.font.size = Pt(11)
                    p_lbl.font.color.rgb = COLOR_TEXT_MUTED
                    p_lbl.space_before = Pt(3)

            except Exception as e:
                print(f"[PPTX Image Error] Failed to place image {assigned_img}: {e}")
                _draw_metric_cards(slide, right_x, right_w, metrics)
        else:
            _draw_metric_cards(slide, right_x, right_w, metrics)


def _draw_metric_cards(slide, right_x: Inches, right_w: Inches, metrics: List[Dict[str, Any]]):
    card_height = Inches(1.4)
    for i, m in enumerate(metrics[:3]):
        m_y = Inches(2.0) + i * (card_height + Inches(0.25))
        m_card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            right_x, m_y, right_w, card_height
        )
        m_card.fill.solid()
        m_card.fill.fore_color.rgb = COLOR_BG_CARD
        m_card.line.color.rgb = COLOR_PRIMARY
        m_card.line.width = Pt(1.5)

        mtb = slide.shapes.add_textbox(right_x + Inches(0.25), m_y + Inches(0.2), right_w - Inches(0.5), card_height - Inches(0.4))
        mtf = mtb.text_frame
        mtf.word_wrap = True

        p_val = mtf.paragraphs[0]
        p_val.text = m.get("value", "")
        p_val.font.name = "Calibri"
        p_val.font.size = Pt(22)
        p_val.font.bold = True
        p_val.font.color.rgb = COLOR_ACCENT

        p_lbl = mtf.add_paragraph()
        p_lbl.text = m.get("label", "")
        p_lbl.font.name = "Calibri"
        p_lbl.font.size = Pt(11)
        p_lbl.font.color.rgb = COLOR_TEXT_MUTED
        p_lbl.space_before = Pt(3)


def _parse_markdown_to_slides(markdown_text: str, default_title: str) -> List[Dict[str, Any]]:
    """
    Parses structured slide markdown headers into slide objects.
    Filters out document-level titles and empty placeholder slides.
    """
    slides = []
    current_slide = None

    lines = markdown_text.split("\n")
    for line in lines:
        raw = line.strip()
        if not raw:
            continue

        # Ignore deck-level announcements, links, or top-level '# ...'
        if re.search(r'download.*\.pptx|presentation deck ready|download powerpoint|setting up your presentation', raw, re.IGNORECASE):
            continue
        if re.match(r'^#\s+(?:Professional\s+)?(?:Presentation\s+Deck|Executive\s+Deck|Financial\s+Review)', raw, re.IGNORECASE):
            continue

        # Match Slide Headers: "## Slide 1: Executive Overview", "### Slide 2: Revenue", "## 1. Title"
        header_match = re.match(r'^(?:#{1,3})\s*(?:Slide\s*\d+[:\-]?\s*|\d+[\.\)]\s*)?(.*)', raw, re.IGNORECASE)
        # Only treat as a slide header if it has 'Slide' keyword OR starts with ## and is not a sub-bullet
        is_slide_header = bool(re.search(r'slide\s*\d+', raw, re.IGNORECASE)) or raw.startswith("## ")

        if is_slide_header and header_match:
            h_text = header_match.group(1).strip()
            # Clean emojis & markdown
            clean_title = re.sub(r'[^\w\s\(\)\-\&]', '', h_text).strip()
            if not clean_title or len(clean_title) < 2:
                clean_title = f"Slide {len(slides) + 1}"

            if current_slide and (current_slide["bullets"] or current_slide["metrics"]):
                slides.append(current_slide)

            current_slide = {
                "title": clean_title,
                "bullets": [],
                "metrics": []
            }
            continue

        # Bullet point detection
        if (raw.startswith("- ") or raw.startswith("* ") or re.match(r'^\d+\.\s+', raw)) and current_slide:
            clean_b = re.sub(r'^[-*]\s+|\d+\.\s+', '', raw).strip()
            clean_b = re.sub(r'[*_`]', '', clean_b)

            # Check if this bullet is a KPI metric like "Sales: ₹1.25 Cr" or "Gross Margin: 27.9%"
            metric_match = re.search(r'([A-Za-z\s]+)[:=]\s*(₹[\d\.]+[L|Cr|K]?|[\d\.]+%)', clean_b)
            if metric_match and len(current_slide["metrics"]) < 3:
                current_slide["metrics"].append({
                    "label": metric_match.group(1).strip()[:25],
                    "value": metric_match.group(2).strip()
                })

            if len(current_slide["bullets"]) < 6:
                current_slide["bullets"].append(clean_b[:120])
            continue

        # Regular text as bullet if no bullets yet
        if current_slide and len(current_slide["bullets"]) < 4 and len(raw) > 10:
            clean_txt = re.sub(r'[*_`#]', '', raw).strip()
            current_slide["bullets"].append(clean_txt[:120])

    if current_slide and (current_slide["bullets"] or current_slide["metrics"]):
        slides.append(current_slide)

    # Filter out empty slides
    valid_slides = [s for s in slides if s.get("bullets") or s.get("metrics")]

    if not valid_slides:
        valid_slides.append({
            "title": default_title,
            "bullets": ["Financial performance summary overview", "Detailed operational breakdown", "Strategic recommendations"],
            "metrics": [{"label": "Status", "value": "Active"}]
        })

    return valid_slides
