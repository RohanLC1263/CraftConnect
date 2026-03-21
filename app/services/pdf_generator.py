"""
CraftConnect â€” Premium Artisan Report
Poppins (body) + Lora (headings)
Terracotta header | Dark navy border
"""

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase._fontdata import standardFonts
from reportlab.pdfbase.pdfmetrics import Font
from reportlab.pdfbase.ttfonts import TTFont
import textwrap, os
from datetime import datetime
from pathlib import Path

# Resolve custom fonts from either the system font directory or the bundled repo copy.
# If neither is present, fall back to built-in ReportLab fonts so PDF generation still works.
FONT_CANDIDATE_DIRS = [
    Path(os.getenv("CRAFTCONNECT_FONT_DIR", "")),
    Path("/usr/share/fonts/truetype/google-fonts"),
    Path(__file__).resolve().parents[2] / "fonts",
]

FONT_FILES = {
    "Poppins": "Poppins-Regular.ttf",
    "Poppins-Bold": "Poppins-Bold.ttf",
    "Poppins-Medium": "Poppins-Medium.ttf",
    "Poppins-Light": "Poppins-Light.ttf",
    "Poppins-Italic": "Poppins-Italic.ttf",
    "Lora": "Lora-Variable.ttf",
    "Lora-Italic": "Lora-Italic-Variable.ttf",
}

FALLBACK_FONTS = {
    "Poppins": "Helvetica",
    "Poppins-Bold": "Helvetica-Bold",
    "Poppins-Medium": "Helvetica-Bold",
    "Poppins-Light": "Helvetica",
    "Poppins-Italic": "Helvetica-Oblique",
    "Lora": "Times-Roman",
    "Lora-Italic": "Times-Italic",
}


def _register_font_alias(alias, base_name):
    if alias not in pdfmetrics.getRegisteredFontNames():
        if base_name not in standardFonts:
            raise ValueError(f"Standard font not available: {base_name}")
        pdfmetrics.registerFont(Font(alias, base_name, "WinAnsiEncoding"))


def _register_fonts():
    font_dir = None
    for candidate in FONT_CANDIDATE_DIRS:
        if candidate and candidate.exists():
            if all((candidate / filename).exists() for filename in FONT_FILES.values()):
                font_dir = candidate
                break

    if font_dir is not None:
        for alias, filename in FONT_FILES.items():
            if alias not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(alias, str(font_dir / filename)))
        return

    for alias, fallback in FALLBACK_FONTS.items():
        _register_font_alias(alias, fallback)


_register_fonts()

# â”€â”€ PALETTE â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
CREAM        = HexColor("#FAF6EF")
TERRACOTTA   = HexColor("#9A3412")
TERRA_DARK   = HexColor("#7C2D12")
TERRA_LIGHT  = HexColor("#FEF3C7")
STEEL_BLUE   = HexColor("#0B1E3D")
TURMERIC     = HexColor("#D97706")
GOLD_LIGHT   = HexColor("#FDE68A")
PEACH        = HexColor("#FECBA1")
CHARCOAL     = HexColor("#1C1917")
GREY_TEXT    = HexColor("#6B7280")
STONE        = HexColor("#E7E5E4")
WHITE        = HexColor("#FFFFFF")
CREAM_DARK   = HexColor("#F5EFE6")

W, H   = A4
BW     = 9 * mm
INNER  = BW + 7 * mm
DETAILS_HEADER_H = 14 * mm
DETAILS_TOP_Y = H - BW - DETAILS_HEADER_H - 10 * mm
BODY_LINE_HEIGHT = 6.2 * mm
BODY_PARAGRAPH_GAP = 3 * mm
DETAILS_BOTTOM_SAFE_Y = BW + 32 * mm


def fmt_craft(raw):
    return raw.replace(
        "CraftClass.", ""
    ).replace("_", " ").title()


def draw_shell(c, page, total, date_str):
    # Cream background
    c.setFillColor(CREAM)
    c.rect(0, 0, W, H, fill=1, stroke=0)

    # Dark navy border â€” all 4 sides
    c.setFillColor(STEEL_BLUE)
    c.rect(0, H-BW, W, BW, fill=1, stroke=0)
    c.rect(0, 0, W, BW, fill=1, stroke=0)
    c.rect(0, 0, BW, H, fill=1, stroke=0)
    c.rect(W-BW, 0, BW, H, fill=1, stroke=0)

    # Terracotta inner accent line
    off = BW + 1.8*mm
    c.setStrokeColor(TERRACOTTA)
    c.setLineWidth(1.4)
    c.line(off, BW, off, H-BW)
    c.line(W-off, BW, W-off, H-BW)
    c.line(BW, H-off, W-BW, H-off)
    c.line(BW, off, W-BW, off)

    # Turmeric second inner accent line
    off2 = BW + 3.5*mm
    c.setStrokeColor(TURMERIC)
    c.setLineWidth(0.45)
    c.line(off2, BW, off2, H-BW)
    c.line(W-off2, BW, W-off2, H-BW)
    c.line(BW, H-off2, W-BW, H-off2)
    c.line(BW, off2, W-BW, off2)

    # Corner ornaments
    sq = 6*mm
    for cx2, cy2 in [
        (BW, H-BW-sq),
        (W-BW-sq, H-BW-sq),
        (BW, BW),
        (W-BW-sq, BW)
    ]:
        c.setFillColor(STEEL_BLUE)
        c.rect(cx2, cy2, sq, sq,
               fill=1, stroke=0)
        c.setFillColor(TERRACOTTA)
        c.rect(cx2+1.2*mm, cy2+1.2*mm,
               sq-2.4*mm, sq-2.4*mm,
               fill=1, stroke=0)
        c.setFillColor(TURMERIC)
        c.circle(cx2+sq/2, cy2+sq/2,
                 1.3*mm, fill=1, stroke=0)

    # Page number in bottom border
    c.setFillColor(PEACH)
    c.setFont("Poppins", 7)
    pg = f"{page}  /  {total}"
    pw = c.stringWidth(pg, "Poppins", 7)
    c.drawString((W-pw)/2, BW/2 - 1.5*mm, pg)


def divider(c, y, x1, x2):
    mid = (x1+x2)/2
    c.setStrokeColor(TERRACOTTA)
    c.setLineWidth(0.7)
    c.line(x1, y, mid-8*mm, y)
    c.line(mid+8*mm, y, x2, y)
    c.setFillColor(TERRACOTTA)
    dm = 2.2*mm
    p = c.beginPath()
    p.moveTo(mid, y+dm)
    p.lineTo(mid+dm, y)
    p.lineTo(mid, y-dm)
    p.lineTo(mid-dm, y)
    p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.setFillColor(TURMERIC)
    c.circle(mid-12*mm, y, 0.9*mm,
             fill=1, stroke=0)
    c.circle(mid+12*mm, y, 0.9*mm,
             fill=1, stroke=0)


def section_label(c, text, y, x, w):
    c.setFont("Poppins-Bold", 13)
    c.setFillColor(TERRACOTTA)
    c.drawString(x, y, text)
    c.setStrokeColor(TERRACOTTA)
    c.setLineWidth(1.4)
    c.line(x, y-2.2*mm, x+w, y-2.2*mm)
    c.setStrokeColor(TURMERIC)
    c.setLineWidth(0.4)
    c.line(x, y-3.8*mm, x+w, y-3.8*mm)
    return y - 9*mm


def start_details_page(c, craft, date_str, page_num, total_pages, continued=False):
    draw_shell(c, page_num, total_pages, date_str)

    c.setFillColor(TERRACOTTA)
    c.rect(BW, H-BW-DETAILS_HEADER_H,
            W-2*BW, DETAILS_HEADER_H,
            fill=1, stroke=0)
    c.setStrokeColor(TURMERIC)
    c.setLineWidth(1.5)
    c.line(BW, H-BW-DETAILS_HEADER_H,
            W-BW, H-BW-DETAILS_HEADER_H)
    c.setFillColor(WHITE)
    c.setFont("Lora", 11 if continued else 13)
    header_text = (
        f"Artwork Details  \u2014  {craft}  (continued)"
        if continued else
        f"Artwork Details  \u2014  {craft}"
    )
    header_width = c.stringWidth(header_text, "Lora", 11 if continued else 13)
    c.drawString((W-header_width)/2, H-BW-9*mm, header_text)

    return DETAILS_TOP_Y


def ensure_details_space(c, cur_y, required_height, craft, date_str, page_num, total_pages):
    if cur_y - required_height >= DETAILS_BOTTOM_SAFE_Y:
        return cur_y, page_num

    c.showPage()
    page_num += 1
    cur_y = start_details_page(
        c, craft, date_str, page_num, total_pages, continued=True
    )
    return cur_y, page_num


def wrap(text, font, size, max_w, c):
    avg = size * 0.52
    chars = max(1, int(max_w / avg))
    out = []
    for para in str(text).split('\n'):
        para = para.strip()
        if para:
            out.extend(
                textwrap.wrap(para, width=chars)
            )
            out.append(None)
    return out


def generate_artisan_report_pdf(
        mission_id, image_path,
        craft_identity, listing_draft,
        output_path):

    craft  = fmt_craft(craft_identity)
    
    def _val(x, default=""):
        if not x: return default
        if isinstance(x, dict): return x.get("content", default)
        return str(x)

    title  = _val(listing_draft.get("title"), "Handmade Artwork")
    short  = _val(listing_draft.get("short_description"), "")
    full = _val(
        listing_draft.get("description_markdown") or
        listing_draft.get("full_description") or
        listing_draft.get("description"), ""
    )
    
    print(f"DEBUG full length: {len(full)}")
    print(f"DEBUG full keys: {list(listing_draft.keys())}")
    
    feats_raw = listing_draft.get("bullet_points") or \
                listing_draft.get("key_features") or []
    feats = [_val(f) for f in feats_raw]
    
    date_str = datetime.now().strftime("%d %B %Y")

    cv = canvas.Canvas(output_path,
                       pagesize=A4)
    cx = INNER + 1*mm
    cw = W - 2*INNER - 2*mm

    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    # PAGE 1 â€” HERO
    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    draw_shell(cv, 1, 2, date_str)

    # Terracotta header strip
    hdr_h = 17*mm
    hdr_y = H - BW - hdr_h
    cv.setFillColor(TERRACOTTA)
    cv.rect(BW, hdr_y, W-2*BW, hdr_h,
            fill=1, stroke=0)
    cv.setStrokeColor(TURMERIC)
    cv.setLineWidth(1.6)
    cv.line(BW, hdr_y+hdr_h,
            W-BW, hdr_y+hdr_h)
    cv.line(BW, hdr_y, W-BW, hdr_y)

    # CraftConnect in header
    cv.setFont("Lora", 20)
    cv.setFillColor(WHITE)
    cc = "CraftConnect"
    ccw = cv.stringWidth(cc, "Lora", 20)
    cv.drawString((W-ccw)/2,
                  hdr_y + 9*mm, cc)

    # Tagline
    cv.setFont("Lora-Italic", 8.5)
    cv.setFillColor(PEACH)
    tag = "Preserving India's Living Art Traditions"
    tw = cv.stringWidth(
         tag, "Lora-Italic", 8.5)
    cv.drawString((W-tw)/2,
                  hdr_y + 3.5*mm, tag)

    # Date top-right
    cv.setFont("Poppins", 7)
    cv.setFillColor(GOLD_LIGHT)
    dw2 = cv.stringWidth(
          date_str, "Poppins", 7)
    cv.drawString(
        W - BW - 5*mm - dw2,
        hdr_y + hdr_h - 5*mm, date_str)

    cur_y = hdr_y - 5*mm

    # Short description box
    sd_lines = wrap(short, "Lora-Italic",
                    10.5, cw-10*mm, cv)
    sd_text  = [l for l in sd_lines
                if l is not None]
    line_h   = 6.5*mm
    sd_h_needed = len(sd_text) * line_h + 18*mm

    # Step 3: Calculate total space and image height
    total = hdr_y - 5*mm - (BW + 14*mm)
    below_image_needed = (
        9*mm          # gap after image
        + 9*mm        # title line 1
        + 7.5*mm      # subtitle
        + 2*mm        # gap
        + 5*mm        # divider
        + 6*mm        # gap
        + sd_h_needed # short desc box
    )
    img_h = max(80*mm, total - below_image_needed)
    img_y = cur_y - img_h
    img_x = cx
    img_w = cw

    # Shadow
    cv.setFillColor(HexColor("#C4B49A"))
    cv.rect(img_x+2.5*mm, img_y-2.5*mm,
            img_w, img_h, fill=1, stroke=0)

    # Image background
    cv.setFillColor(CREAM_DARK)
    cv.rect(img_x, img_y, img_w, img_h,
            fill=1, stroke=0)

    # Draw image
    if image_path and os.path.exists(image_path):
        try:
            ir = ImageReader(image_path)
            iw, ih = ir.getSize()
            ratio = min(img_w/iw, img_h/ih) * 0.97
            dw3 = iw*ratio
            dh3 = ih*ratio
            cv.drawImage(ir,
                img_x+(img_w-dw3)/2,
                img_y+(img_h-dh3)/2,
                dw3, dh3,
                preserveAspectRatio=True,
                mask='auto')
        except Exception:
            pass

    # Double frame
    cv.setStrokeColor(TERRACOTTA)
    cv.setLineWidth(2.5)
    cv.rect(img_x, img_y, img_w, img_h,
            fill=0, stroke=1)
    cv.setStrokeColor(TURMERIC)
    cv.setLineWidth(0.8)
    p2 = 1.8*mm
    cv.rect(img_x+p2, img_y+p2,
            img_w-2*p2, img_h-2*p2,
            fill=0, stroke=1)

    cur_y = img_y - 9*mm

    # Product title â€” Poppins-Bold
    parts = [p.strip() for p in title.split('|')]
    cv.setFont("Poppins-Bold", 19)
    cv.setFillColor(STEEL_BLUE)
    p1 = parts[0] if parts else title
    p1w = cv.stringWidth(p1, "Poppins-Bold", 19)
    while p1w > cw and len(p1) > 10:
        p1 = p1[:int(len(p1)*0.93)]+"..."
        p1w = cv.stringWidth(p1, "Poppins-Bold", 19)
    cv.drawString(cx + (cw-p1w)/2, cur_y, p1)
    cur_y -= 9*mm

    # Subtitle â€” Poppins-Bold terracotta
    if len(parts) > 1:
        sub = "  \u00B7  ".join(parts[1:])
        cv.setFillColor(TERRACOTTA)
        # Auto-reduce font size until subtitle fits on one line
        sub_size = 10.5
        while sub_size >= 7.0:
            cv.setFont("Poppins-Bold", sub_size)
            sw2 = cv.stringWidth(sub, "Poppins-Bold", sub_size)
            if sw2 <= cw:
                break
            sub_size -= 0.5
        cv.setFont("Poppins-Bold", sub_size)
        sw2 = cv.stringWidth(sub, "Poppins-Bold", sub_size)
        if sw2 <= cw:
            # Fits on one line
            cv.drawString(cx+(cw-sw2)/2, cur_y, sub)
            cur_y -= 7.5*mm
        else:
            # Still too long — wrap by segments not characters
            segments = [s.strip() for s in sub.split("\u00B7")]
            mid = len(segments) // 2
            line1 = "  \u00B7  ".join(segments[:mid])
            line2 = "  \u00B7  ".join(segments[mid:])
            for line in [line1, line2]:
                lw = cv.stringWidth(line, "Poppins-Bold", sub_size)
                cv.drawString(cx+(cw-lw)/2, cur_y, line)
                cur_y -= 7*mm

    cur_y -= 2*mm
    divider(cv, cur_y, cx, cx+cw)
    cur_y -= 6*mm

    # craftconnect.in at bottom
    cv.setFont("Poppins-Light", 7.5)
    cv.setFillColor(GREY_TEXT)
    stamp = "craftconnect.in"
    stw = cv.stringWidth(stamp, "Poppins-Light", 7.5)
    cv.drawString((W-stw)/2, BW + 4*mm, stamp)

    # Short description box (full height)
    sd_h = sd_h_needed
    box_x = cx
    box_y = cur_y - sd_h

    # Amber fill
    cv.setFillColor(TERRA_LIGHT)
    cv.rect(box_x, box_y, cw, sd_h, fill=1, stroke=0)
    # Terracotta left bar
    cv.setFillColor(TERRACOTTA)
    cv.rect(box_x, box_y, 4.5*mm, sd_h, fill=1, stroke=0)
    # Navy border
    cv.setStrokeColor(STEEL_BLUE)
    cv.setLineWidth(1.0)
    cv.rect(box_x, box_y, cw, sd_h, fill=0, stroke=1)

    # Decorative quote mark
    cv.setFont("Lora", 28)
    cv.setFillColor(HexColor("#F5C89A"))
    cv.drawString(box_x + 6*mm, box_y + sd_h - 10*mm, "\u201C")

    # Short description text
    txt_x = box_x + 9*mm
    txt_y = box_y + sd_h - 6*mm
    cv.setFont("Lora-Italic", 10.5)
    cv.setFillColor(CHARCOAL)
    for line in sd_lines:
        if line is None:
            txt_y -= 2*mm
            continue
        cv.drawString(txt_x, txt_y, line)
        txt_y -= line_h

    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    # PAGE 2 â€” DETAILS
    # â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
    details_total_pages = 3
    details_page_num = 2
    cv.showPage()
    cur_y = start_details_page(
        cv, craft, date_str,
        details_page_num,
        details_total_pages
    )

    # About This Artwork
    cur_y, details_page_num = ensure_details_space(
        cv, cur_y, 14*mm,
        craft, date_str,
        details_page_num,
        details_total_pages
    )
    cur_y = section_label(
        cv, "About This Artwork",
        cur_y, cx, cw)

    full_lines = wrap(
        full, "Poppins", 10.5, cw, cv)
    cv.setFont("Poppins", 10.5)
    cv.setFillColor(CHARCOAL)

    for line in full_lines:
        if line is None:
            cur_y, details_page_num = ensure_details_space(
                cv, cur_y, BODY_PARAGRAPH_GAP,
                craft, date_str,
                details_page_num,
                details_total_pages
            )
            cur_y -= BODY_PARAGRAPH_GAP
            continue
        cur_y, details_page_num = ensure_details_space(
            cv, cur_y, BODY_LINE_HEIGHT,
            craft, date_str,
            details_page_num,
            details_total_pages
        )
        cv.setFont("Poppins", 10.5)
        cv.setFillColor(CHARCOAL)
        cv.drawString(cx, cur_y, line)
        cur_y -= BODY_LINE_HEIGHT

    cur_y, details_page_num = ensure_details_space(
        cv, cur_y, 6*mm,
        craft, date_str,
        details_page_num,
        details_total_pages
    )
    cur_y -= 6*mm

    # Key Features
    col_w = (cw - 6*mm) / 2
    lefts  = feats[:3]
    rights = feats[3:]

    feature_height = 0
    if feats:
        for feat_group in (lefts, rights):
            column_height = 0
            for feat in feat_group:
                txt = str(feat).strip().lstrip("\u2022- ")
                lines = textwrap.wrap(
                    txt,
                    width=int(col_w/(10.5*0.58))
                ) or [txt]
                column_height += len(lines) * 6.5*mm
            feature_height = max(feature_height, column_height)

    cur_y, details_page_num = ensure_details_space(
        cv, cur_y, 14*mm + feature_height,
        craft, date_str,
        details_page_num,
        details_total_pages
    )
    cur_y = section_label(
        cv, "Key Features",
        cur_y, cx, cw)

    if feats:
        ly = ry = cur_y
        dm = 2*mm

        for feat in lefts:
            txt = str(feat).strip().lstrip("\u2022- ")
            cv.setFillColor(TERRACOTTA)
            bp = cv.beginPath()
            bx2 = cx + 2.5*mm
            by2 = ly + 1.5*mm
            bp.moveTo(bx2, by2+dm)
            bp.lineTo(bx2+dm, by2)
            bp.lineTo(bx2, by2-dm)
            bp.lineTo(bx2-dm, by2)
            bp.close()
            cv.drawPath(bp, fill=1,
                        stroke=0)
            cv.setFont("Poppins", 10.5)
            cv.setFillColor(CHARCOAL)
            lns = textwrap.wrap(txt,
                width=int(col_w/(10.5*0.58)))
            for i, xl in enumerate(lns):
                cv.drawString(cx+6*mm, ly, xl)
                ly -= 6.5*mm
            ly -= 2.5*mm

        rx = cx + col_w + 6*mm
        for feat in rights:
            txt = str(feat).strip().lstrip("\u2022- ")
            cv.setFillColor(TERRACOTTA)
            bp = cv.beginPath()
            bx2 = rx + 2.5*mm
            by2 = ry + 1.5*mm
            bp.moveTo(bx2, by2+dm)
            bp.lineTo(bx2+dm, by2)
            bp.lineTo(bx2, by2-dm)
            bp.lineTo(bx2-dm, by2)
            bp.close()
            cv.drawPath(bp, fill=1,
                        stroke=0)
            cv.setFont("Poppins", 10.5)
            cv.setFillColor(CHARCOAL)
            lns = textwrap.wrap(txt,
                width=int(col_w/(10.5*0.58)))
            for i, xl in enumerate(lns):
                cv.drawString(rx+6*mm, ry, xl)
                ry -= 6.5*mm
            ry -= 2.5*mm

        cur_y = min(ly, ry) - 5*mm

    # Tags section
    tags_raw = listing_draft.get("tags", [])
    if tags_raw:
        tags = [
            ("#" + t.lstrip("#").strip().replace(" ", "_"))
            for t in tags_raw
            if t and str(t).strip()
        ]
        if tags:
            cur_y, details_page_num = ensure_details_space(
                cv, cur_y, 20*mm,
                craft, date_str,
                details_page_num,
                details_total_pages
            )
            cur_y = section_label(
                cv, "Tags",
                cur_y, cx, cw)
            tags_line = "  ".join(tags)
            cv.setFont("Poppins", 9)
            cv.setFillColor(TERRACOTTA)
            # Wrap tags across multiple lines if needed
            tag_size = 9
            words = tags_line.split("  ")
            line_buf = []
            for word in words:
                test = "  ".join(line_buf + [word])
                if cv.stringWidth(
                    test, "Poppins", tag_size
                ) > cw and line_buf:
                    tl = "  ".join(line_buf)
                    tlw = cv.stringWidth(
                        tl, "Poppins", tag_size)
                    cv.drawString(
                        cx+(cw-tlw)/2, cur_y, tl)
                    cur_y -= 6*mm
                    line_buf = [word]
                else:
                    line_buf.append(word)
            if line_buf:
                tl = "  ".join(line_buf)
                tlw = cv.stringWidth(
                    tl, "Poppins", tag_size)
                cv.drawString(
                    cx+(cw-tlw)/2, cur_y, tl)
                cur_y -= 6*mm

    cv.save()
    return output_path
