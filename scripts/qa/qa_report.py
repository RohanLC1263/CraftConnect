"""
QA Report PDF Generator
Self-contained — no dependency on
main project pdf_generator.py
"""

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
from datetime import datetime

FONTS_DIR = Path(__file__).parent / "fonts"


def register_fonts():
    """Register fonts from local fonts/ directory."""
    try:
        pdfmetrics.registerFont(TTFont(
            "Poppins",
            str(FONTS_DIR / "Poppins-Regular.ttf")
        ))
        pdfmetrics.registerFont(TTFont(
            "Poppins-Bold",
            str(FONTS_DIR / "Poppins-Bold.ttf")
        ))
        pdfmetrics.registerFont(TTFont(
            "Lora",
            str(FONTS_DIR / "Lora-VariableFont.ttf")
        ))
        return True
    except Exception as e:
        print(f"Font registration warning: {e}")
        return False


def generate_qa_report(
    summaries: list,
    output_path: str,
    total_tested: int,
    total_passed: int,
    overall_avg: float,
    elapsed_seconds: float
):
    fonts_ok = register_fonts()
    body_font = "Poppins" if fonts_ok else "Helvetica"
    bold_font = "Poppins-Bold" if fonts_ok else "Helvetica-Bold"
    heading_font = "Lora" if fonts_ok else "Helvetica-Bold"

    W, H = A4
    c = canvas.Canvas(output_path, pagesize=A4)

    def new_page():
        c.showPage()
        return H - 20 * mm

    def draw_header(title: str, y: float):
        c.setFillColor(colors.HexColor("#2D1B00"))
        c.setFont(heading_font, 22)
        c.drawString(20 * mm, y, title)
        c.setStrokeColor(colors.HexColor("#C17F24"))
        c.setLineWidth(1)
        c.line(20 * mm, y - 3 * mm, W - 20 * mm, y - 3 * mm)
        return y - 15 * mm

    def status_color(status: str):
        if "READY" in status:
            return colors.HexColor("#2E7D32")
        elif "REVIEW" in status:
            return colors.HexColor("#F57F17")
        else:
            return colors.HexColor("#C62828")

    def safe_draw(text: str, x: float, y: float, max_width: float = 0):
        """Draw text safely, truncating if needed."""
        safe_text = str(text).encode("ascii", errors="replace").decode("ascii")
        if max_width > 0:
            # Rough truncation (approx 2.5pt per char at 9pt)
            max_chars = int(max_width / 2.2)
            if len(safe_text) > max_chars:
                safe_text = safe_text[:max_chars] + "..."
        c.drawString(x, y, safe_text)

    # ══════════════════════════════════════════
    # PAGE 1 — COVER
    # ══════════════════════════════════════════
    c.setFillColor(colors.HexColor("#2D1B00"))
    c.rect(0, 0, W, H, fill=1)

    c.setFillColor(colors.white)
    c.setFont(heading_font, 32)
    c.drawCentredString(W / 2, H * 0.65, "CraftConnect")
    c.setFont(heading_font, 20)
    c.drawCentredString(W / 2, H * 0.58, "QA Pipeline Report")

    c.setFont(body_font, 12)
    c.drawCentredString(
        W / 2, H * 0.50,
        datetime.now().strftime("%B %d, %Y  %H:%M")
    )

    pass_rate = round(total_passed / max(total_tested, 1) * 100, 1)
    overall_status = (
        "READY FOR DEMO"
        if overall_avg >= 70
        else "NEEDS REVIEW"
        if overall_avg >= 50
        else "NOT READY"
    )

    c.setFont(bold_font, 16)
    status_col = (
        colors.HexColor("#4CAF50") if overall_avg >= 70
        else colors.HexColor("#FF9800") if overall_avg >= 50
        else colors.HexColor("#F44336")
    )
    c.setFillColor(status_col)
    c.drawCentredString(W / 2, H * 0.42, overall_status)

    c.setFillColor(colors.white)
    c.setFont(body_font, 11)
    c.drawCentredString(
        W / 2, H * 0.35,
        f"Images Tested: {total_tested}  |  "
        f"Passed: {total_passed}  |  "
        f"Pass Rate: {pass_rate}%"
    )
    c.drawCentredString(
        W / 2, H * 0.31,
        f"Overall Score: {overall_avg:.1f}/100  |  "
        f"Runtime: {elapsed_seconds:.0f}s"
    )

    # ══════════════════════════════════════════
    # PAGE 2 — SCORECARD
    # ══════════════════════════════════════════
    c.showPage()
    y = H - 20 * mm
    y = draw_header("Executive Scorecard", y)

    col_x = [20, 65, 95, 120, 145, 165]
    headers = ["Artform", "Tested", "Passed", "Avg Score", "Pass Rate", "Status"]
    c.setFont(bold_font, 9)
    c.setFillColor(colors.HexColor("#2D1B00"))
    for i, h in enumerate(headers):
        c.drawString(col_x[i] * mm, y, h)
    y -= 6 * mm

    c.setLineWidth(0.5)
    c.setStrokeColor(colors.HexColor("#C17F24"))
    c.line(20 * mm, y + 2 * mm, W - 20 * mm, y + 2 * mm)

    for s in summaries:
        c.setFont(body_font, 9)
        row_color = status_color(s.get("status", ""))
        vals = [
            s["artform"].replace("_", " "),
            str(s.get("tested", 0)),
            str(s.get("passed", 0)),
            f"{s.get('avg_score', 0):.1f}",
            f"{s.get('pass_rate', 0)}%",
            s.get("status", "")
        ]
        for i, v in enumerate(vals):
            if i == 5:
                c.setFillColor(row_color)
            else:
                c.setFillColor(colors.HexColor("#1A1A1A"))
            # ASCII-safe for status emoji
            safe_v = str(v).encode("ascii", errors="replace").decode("ascii")
            c.drawString(col_x[i] * mm, y, safe_v)
        y -= 8 * mm
        if y < 30 * mm:
            y = new_page()

    # ══════════════════════════════════════════
    # PAGES 3+ — ONE PER ARTFORM
    # ══════════════════════════════════════════
    for s in summaries:
        c.showPage()
        y = H - 20 * mm
        artform_title = s["artform"].replace("_", " ").title()
        y = draw_header(artform_title, y)

        stat = s.get("status", "")
        c.setFillColor(status_color(stat))
        c.setFont(bold_font, 12)
        safe_stat = stat.encode("ascii", errors="replace").decode("ascii")
        c.drawString(20 * mm, y, safe_stat)
        y -= 8 * mm

        c.setFillColor(colors.HexColor("#1A1A1A"))
        c.setFont(body_font, 10)
        c.drawString(
            20 * mm, y,
            f"Tested: {s.get('tested', 0)} images  |  "
            f"Passed: {s.get('passed', 0)}  |  "
            f"Avg Score: {s.get('avg_score', 0):.1f}/100  |  "
            f"Pass Rate: {s.get('pass_rate', 0)}%"
        )
        y -= 12 * mm

        results = s.get("results", [])
        if results:
            # Best and worst
            best = max(results, key=lambda r: r["scores"]["overall"])
            worst = min(results, key=lambda r: r["scores"]["overall"])

            c.setFont(bold_font, 10)
            c.setFillColor(colors.HexColor("#2D1B00"))
            c.drawString(20 * mm, y, "Best Performing:")
            y -= 6 * mm
            c.setFont(body_font, 9)
            c.setFillColor(colors.HexColor("#1A1A1A"))
            excerpt = (best.get("listing_excerpt", "") or "")[:150]
            safe_draw(
                f"{best['image']} (Score: {best['scores']['overall']}) - {excerpt}",
                20 * mm, y, W - 40 * mm
            )
            y -= 10 * mm

            c.setFont(bold_font, 10)
            c.setFillColor(colors.HexColor("#C62828"))
            c.drawString(20 * mm, y, "Needs Improvement:")
            y -= 6 * mm
            c.setFont(body_font, 9)
            c.setFillColor(colors.HexColor("#1A1A1A"))
            excerpt = (worst.get("listing_excerpt", "") or "")[:150]
            safe_draw(
                f"{worst['image']} (Score: {worst['scores']['overall']}) - {excerpt}",
                20 * mm, y, W - 40 * mm
            )
            y -= 12 * mm

            # Cultural terms analysis
            all_found = []
            all_missing = []
            all_contamination = []
            for r in results:
                all_found.extend(r.get("terms_found", []))
                all_missing.extend(r.get("terms_missing", []))
                all_contamination.extend(r.get("contamination_found", []))

            c.setFont(bold_font, 10)
            c.setFillColor(colors.HexColor("#2D1B00"))
            c.drawString(20 * mm, y, "Cultural Terms Analysis:")
            y -= 6 * mm

            c.setFont(body_font, 9)
            c.setFillColor(colors.HexColor("#2E7D32"))
            found_unique = list(set(all_found))
            safe_draw(f"Found: {', '.join(found_unique) or 'none'}", 20 * mm, y, W - 40 * mm)
            y -= 5 * mm

            c.setFillColor(colors.HexColor("#C62828"))
            missing_unique = list(set(all_missing))
            safe_draw(f"Missing: {', '.join(missing_unique) or 'none'}", 20 * mm, y, W - 40 * mm)
            y -= 5 * mm

            contam_unique = list(set(all_contamination))
            if contam_unique:
                c.setFillColor(colors.HexColor("#F57F17"))
                safe_draw(f"Contamination: {', '.join(contam_unique)}", 20 * mm, y, W - 40 * mm)
                y -= 5 * mm

            # Errors
            errors = [r for r in results if r.get("error")]
            if errors:
                c.setFillColor(colors.HexColor("#C62828"))
                c.drawString(20 * mm, y, f"Errors: {len(errors)} tests failed with exceptions")
                y -= 5 * mm

    # ══════════════════════════════════════════
    # FINAL PAGE — RECOMMENDATIONS
    # ══════════════════════════════════════════
    c.showPage()
    y = H - 20 * mm
    y = draw_header("Recommendations", y)

    ready = [s for s in summaries if "READY" in s.get("status", "")]
    review = [s for s in summaries if "REVIEW" in s.get("status", "")]
    fix = [s for s in summaries if "FIX" in s.get("status", "")]

    c.setFont(bold_font, 11)
    c.setFillColor(colors.HexColor("#2E7D32"))
    c.drawString(20 * mm, y, f"Ready for demo ({len(ready)} artforms):")
    y -= 6 * mm
    c.setFont(body_font, 10)
    c.setFillColor(colors.HexColor("#1A1A1A"))
    for s in ready:
        name = s['artform'].replace('_', ' ').title()
        c.drawString(25 * mm, y, f"[PASS] {name} - avg {s['avg_score']:.1f}/100")
        y -= 5 * mm

    y -= 5 * mm
    if review:
        c.setFont(bold_font, 11)
        c.setFillColor(colors.HexColor("#F57F17"))
        c.drawString(20 * mm, y, f"Needs review ({len(review)} artforms):")
        y -= 6 * mm
        c.setFont(body_font, 10)
        for s in review:
            c.setFillColor(colors.HexColor("#1A1A1A"))
            name = s['artform'].replace('_', ' ').title()
            c.drawString(25 * mm, y, f"[REVIEW] {name} - avg {s['avg_score']:.1f}/100 - add more ChromaDB knowledge")
            y -= 5 * mm

    y -= 5 * mm
    if fix:
        c.setFont(bold_font, 11)
        c.setFillColor(colors.HexColor("#C62828"))
        c.drawString(20 * mm, y, f"Fix before demo ({len(fix)} artforms):")
        y -= 6 * mm
        c.setFont(body_font, 10)
        for s in fix:
            c.setFillColor(colors.HexColor("#1A1A1A"))
            name = s['artform'].replace('_', ' ').title()
            c.drawString(25 * mm, y, f"[FAIL] {name} - avg {s['avg_score']:.1f}/100 - review visual grounding and ChromaDB chunks")
            y -= 5 * mm

    y -= 10 * mm
    c.setFont(bold_font, 12)
    verdict_color = (
        colors.HexColor("#2E7D32") if overall_avg >= 70
        else colors.HexColor("#F57F17") if overall_avg >= 50
        else colors.HexColor("#C62828")
    )
    c.setFillColor(verdict_color)
    verdict = (
        "PIPELINE IS DEMO READY [PASS]"
        if overall_avg >= 70
        else "PIPELINE NEEDS WORK [REVIEW]"
        if overall_avg >= 50
        else "PIPELINE NOT READY [FAIL]"
    )
    c.drawCentredString(W / 2, y, verdict)

    c.save()
    print(f"Report saved: {output_path}")
