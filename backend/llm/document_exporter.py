"""
document_exporter.py — Flawless Indian court document generation.
Produces PDF (reportlab) and DOCX (python-docx) output.
All text is black, Times New Roman/Times-Roman, A4.
Draft documents (pleadings) get double-spacing + cause title block.
Research/analysis documents get clean report formatting.
"""
import io
import re
from datetime import datetime

# Document types that are pleadings / court filings (need formal layout)
PLEADING_TYPES = {
    "bail", "anticipatory_bail", "notice", "written_statement",
    "writ", "affidavit", "notice_reply", "vakalatnama",
    "quashing", "divorce", "dv", "mact", "consumer",
}

REPORT_TYPES = {
    "research", "analyse", "strategy", "counter",
    "sentencing", "procedure", "chat", "review",
    "cross_examine", "hearing_prep",
}

DOC_LABELS = {
    "bail":              "BAIL APPLICATION",
    "anticipatory_bail": "APPLICATION FOR ANTICIPATORY BAIL",
    "notice":            "LEGAL NOTICE",
    "written_statement": "WRITTEN STATEMENT",
    "writ":              "WRIT PETITION",
    "affidavit":         "AFFIDAVIT",
    "notice_reply":      "REPLY TO LEGAL NOTICE",
    "vakalatnama":       "VAKALATNAMA",
    "research":          "LEGAL RESEARCH MEMO",
    "analyse":           "JUDGMENT ANALYSIS",
    "strategy":          "CASE STRATEGY",
    "counter":           "COUNTER ARGUMENTS",
    "sentencing":        "SENTENCING RESEARCH",
    "procedure":         "PROCEDURE GUIDE",
    "chat":              "LEGAL CONSULTATION NOTE",
    "review":            "CONTRACT REVIEW REPORT",
    "cross_examine":     "CROSS-EXAMINATION BRIEF",
    "hearing_prep":      "HEARING PREPARATION NOTES",
    "conversation":      "CONVERSATION TRANSCRIPT",
}


# ─── Line parser ────────────────────────────────────────────────────────────

def parse_lines(text: str) -> list[dict]:
    """
    Parse raw response text into typed line dicts.
    Supports: blank, divider, h1-h3, bold_label, numbered, bullet, body, prayer.
    """
    result = []
    for raw in text.split("\n"):
        s = raw.strip()
        if not s:
            result.append({"type": "blank", "text": ""})
        elif set(s) <= set("━─=─"):
            result.append({"type": "divider", "text": s})
        elif s.startswith("### "):
            result.append({"type": "h3", "text": s[4:]})
        elif s.startswith("## "):
            result.append({"type": "h2", "text": s[3:]})
        elif s.startswith("# "):
            result.append({"type": "h1", "text": s[2:]})
        elif re.match(r"^\*\s", s) or re.match(r"^[-•]\s", s):
            result.append({"type": "bullet", "text": s[2:].strip()})
        elif re.match(r"^[✓✗⚠→►]\s", s):
            result.append({"type": "bullet", "text": s})
        elif re.match(r"^\d+\.\s", s):
            result.append({"type": "numbered", "text": s})
        elif re.match(r"^[A-Z][A-Z\s\/&()]+:$", s) and len(s) < 80:
            result.append({"type": "section_heading", "text": s})
        elif s.endswith(":") and len(s) < 70 and not re.search(r"[a-z]{3}", s.rstrip(":")):
            result.append({"type": "section_heading", "text": s})
        elif s.isupper() and len(s) < 80:
            result.append({"type": "section_heading", "text": s})
        elif re.match(r"^\*\*(.*)\*\*$", s):
            result.append({"type": "bold_label", "text": re.sub(r"^\*\*|\*\*$", "", s)})
        else:
            result.append({"type": "body", "text": s})
    return result


def _strip_md_bold(text: str) -> str:
    """Remove **bold** markers, returning plain text."""
    return re.sub(r"\*\*(.*?)\*\*", r"\1", text)


# ─── PDF export ─────────────────────────────────────────────────────────────

def build_pdf(
    response: str,
    document_type: str,
    sources: list,
    title: str = None,
    petitioner: str = None,
    respondent: str = None,
    court: str = None,
    case_no: str = None,
    date_str: str = None,
) -> io.BytesIO:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, HRFlowable,
        PageBreak, KeepTogether,
    )

    BLACK = colors.black
    W, H = A4
    is_pleading = document_type in PLEADING_TYPES
    doc_label = title or DOC_LABELS.get(document_type, document_type.replace("_", " ").upper())
    date_display = date_str or datetime.now().strftime("%-d %B %Y")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=3.2 * cm,
        rightMargin=2.5 * cm,
        topMargin=3.0 * cm,
        bottomMargin=3.0 * cm,
        title=doc_label,
        author="Vakeel Dost AI",
    )

    # ── Styles ────────────────────────────────────────────────────────────
    base = {"fontName": "Times-Roman", "textColor": BLACK}
    bold = {**base, "fontName": "Times-Bold"}
    italic = {**base, "fontName": "Times-Italic"}
    bold_it = {**base, "fontName": "Times-BoldItalic"}

    LINE_HEIGHT_SINGLE = 16
    LINE_HEIGHT_DOUBLE = 28  # Indian court pleading standard

    body_leading = LINE_HEIGHT_DOUBLE if is_pleading else LINE_HEIGHT_SINGLE

    S = {
        "main_title":  ParagraphStyle("main_title",  fontSize=13, **bold,
                                      alignment=1, leading=18, spaceAfter=3),
        "sub_title":   ParagraphStyle("sub_title",   fontSize=11, **bold,
                                      alignment=1, leading=16, spaceAfter=2),
        "court_title": ParagraphStyle("court_title", fontSize=12, **bold,
                                      alignment=1, leading=18, spaceAfter=6),
        "date_line":   ParagraphStyle("date_line",   fontSize=10, **base,
                                      alignment=1, leading=14, spaceAfter=8),
        "parties":     ParagraphStyle("parties",     fontSize=12, **base,
                                      alignment=1, leading=20, spaceAfter=4),
        "versus":      ParagraphStyle("versus",      fontSize=12, **bold,
                                      alignment=1, leading=20, spaceAfter=4),
        "party_label": ParagraphStyle("party_label", fontSize=10, **italic,
                                      alignment=2, leading=14, spaceAfter=0),
        "h1":          ParagraphStyle("h1",  fontSize=13, **bold,
                                      spaceBefore=14, spaceAfter=5, leading=18,
                                      alignment=1),
        "h2":          ParagraphStyle("h2",  fontSize=12, **bold,
                                      spaceBefore=10, spaceAfter=4, leading=17),
        "h3":          ParagraphStyle("h3",  fontSize=11, **bold,
                                      spaceBefore=7,  spaceAfter=3, leading=16),
        "section_hd":  ParagraphStyle("section_hd", fontSize=11, **bold,
                                      spaceBefore=10, spaceAfter=3, leading=16,
                                      alignment=1),
        "bold_label":  ParagraphStyle("bold_label",  fontSize=11, **bold,
                                      spaceBefore=6, spaceAfter=2, leading=16),
        "body":        ParagraphStyle("body", fontSize=11, **base,
                                      leading=body_leading,
                                      spaceBefore=2, spaceAfter=4,
                                      firstLineIndent=0),
        "bullet":      ParagraphStyle("bullet", fontSize=11, **base,
                                      leading=body_leading,
                                      leftIndent=18, firstLineIndent=0,
                                      spaceBefore=1, spaceAfter=3),
        "numbered":    ParagraphStyle("numbered", fontSize=11, **base,
                                      leading=body_leading,
                                      leftIndent=20, firstLineIndent=-14,
                                      spaceBefore=2, spaceAfter=4),
        "small":       ParagraphStyle("small", fontSize=9, **base,
                                      alignment=1, leading=12, spaceAfter=2),
        "disclaimer":  ParagraphStyle("disclaimer", fontSize=8,
                                      fontName="Times-Italic", textColor=BLACK,
                                      alignment=1, leading=11, spaceAfter=0),
        "source_name": ParagraphStyle("source_name", fontSize=11, **bold,
                                      leading=15, spaceAfter=1),
        "source_meta": ParagraphStyle("source_meta", fontSize=10, **italic,
                                      leading=14, leftIndent=14, spaceAfter=4),
    }

    def hr(thick=0.75):
        return HRFlowable(width="100%", thickness=thick, color=BLACK,
                          spaceBefore=4, spaceAfter=6)

    def safe_html(text):
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        # **bold** → <b>bold</b>
        text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
        # *italic* → <i>italic</i>
        text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
        return text

    story = []

    # ── Cover / Header ────────────────────────────────────────────────────
    if is_pleading:
        court_display = court or "IN THE COMPETENT COURT"
        story.append(Paragraph(court_display.upper(), S["court_title"]))
        story.append(hr())
        story.append(Spacer(1, 0.3 * cm))

        if petitioner or respondent:
            pet = petitioner or "PETITIONER / COMPLAINANT"
            res = respondent or "RESPONDENT / OPPOSITE PARTY"
            story.append(Paragraph(safe_html(pet), S["parties"]))
            story.append(Paragraph("…Petitioner / Plaintiff / Complainant", S["party_label"]))
            story.append(Spacer(1, 0.1 * cm))
            story.append(Paragraph("VERSUS", S["versus"]))
            story.append(Spacer(1, 0.1 * cm))
            story.append(Paragraph(safe_html(res), S["parties"]))
            story.append(Paragraph("…Respondent / Defendant / Accused", S["party_label"]))
            story.append(Spacer(1, 0.3 * cm))
            story.append(hr())

        if case_no:
            story.append(Paragraph(f"Case No.: {case_no}", S["small"]))

        story.append(Paragraph(doc_label, S["h1"]))
        story.append(Paragraph(f"Dated: {date_display}", S["date_line"]))
        story.append(hr())

    else:
        story.append(Paragraph("VAKEEL DOST AI", S["main_title"]))
        story.append(Paragraph(doc_label, S["sub_title"]))
        story.append(Paragraph(date_display, S["date_line"]))
        story.append(hr())

    # ── Body ─────────────────────────────────────────────────────────────
    lines = parse_lines(response)
    for ln in lines:
        t = safe_html(ln["text"])
        ltype = ln["type"]
        if ltype == "blank":
            story.append(Spacer(1, 4))
        elif ltype == "divider":
            story.append(hr())
        elif ltype == "h1":
            story.append(Paragraph(t, S["h1"]))
        elif ltype == "h2":
            story.append(Paragraph(t, S["h2"]))
        elif ltype == "h3":
            story.append(Paragraph(t, S["h3"]))
        elif ltype == "section_heading":
            story.append(Paragraph(t, S["section_hd"]))
        elif ltype == "bold_label":
            story.append(Paragraph(t, S["bold_label"]))
        elif ltype == "bullet":
            story.append(Paragraph(f"• {t}", S["bullet"]))
        elif ltype == "numbered":
            story.append(Paragraph(t, S["numbered"]))
        else:
            story.append(Paragraph(t, S["body"]))

    # ── Sources appendix ─────────────────────────────────────────────────
    if sources:
        story.append(PageBreak())
        story.append(Paragraph("CITED JUDGMENTS &amp; AUTHORITIES", S["h1"]))
        story.append(hr())
        for i, src in enumerate(sources, 1):
            case = safe_html(src.get("case_name", "Unknown"))
            court_s = src.get("court", "")
            year_s  = src.get("year", "")
            url_s   = src.get("source_url", "")
            meta = " | ".join(x for x in [court_s, str(year_s) if year_s else ""] if x)
            story.append(Paragraph(f"{i}. {case}", S["source_name"]))
            if meta:
                story.append(Paragraph(meta, S["source_meta"]))
            if url_s:
                story.append(Paragraph(url_s, S["source_meta"]))

    # ── Disclaimer ───────────────────────────────────────────────────────
    story.append(Spacer(1, 0.4 * cm))
    story.append(hr(0.5))
    story.append(Paragraph(
        "This document was generated by Vakeel Dost AI and must be reviewed "
        "and verified by the instructed advocate before use in any court proceeding. "
        "All citations, deadlines, and facts must be independently confirmed.",
        S["disclaimer"],
    ))

    # ── Page header / footer ─────────────────────────────────────────────
    def on_page(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("Times-Roman", 8)
        canvas.setFillColorRGB(0, 0, 0)
        # Footer: page number centred
        canvas.drawCentredString(
            W / 2, 1.5 * cm,
            f"— Page {doc_obj.page} —",
        )
        # Header: doc label at top right (from page 2 onward)
        if doc_obj.page > 1:
            canvas.drawRightString(
                W - 2.5 * cm, H - 2.0 * cm,
                doc_label[:60],
            )
        canvas.restoreState()

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    buf.seek(0)
    return buf


# ─── DOCX export ─────────────────────────────────────────────────────────────

def build_docx(
    response: str,
    document_type: str,
    sources: list,
    title: str = None,
    petitioner: str = None,
    respondent: str = None,
    court: str = None,
    case_no: str = None,
    date_str: str = None,
) -> io.BytesIO:
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.enum.section import WD_SECTION

    BLACK = RGBColor(0, 0, 0)
    FONT = "Times New Roman"

    is_pleading = document_type in PLEADING_TYPES
    doc_label = title or DOC_LABELS.get(document_type, document_type.replace("_", " ").upper())
    date_display = date_str or datetime.now().strftime("%-d %B %Y")
    line_spacing = 2.0 if is_pleading else 1.15

    doc = Document()

    # ── Page setup — A4, Indian court standard margins ───────────────────
    sec = doc.sections[0]
    sec.page_height   = Cm(29.7)
    sec.page_width    = Cm(21.0)
    sec.top_margin    = Cm(3.0)
    sec.bottom_margin = Cm(3.0)
    sec.left_margin   = Cm(3.2)
    sec.right_margin  = Cm(2.5)

    # ── Header / footer ──────────────────────────────────────────────────
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.5)
    footer = sec.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run()
    fr.font.name  = FONT
    fr.font.size  = Pt(8)
    fr.font.color.rgb = BLACK
    # Insert PAGE field
    fldChar1 = OxmlElement("w:fldChar"); fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText"); instrText.set(qn("xml:space"), "preserve"); instrText.text = " PAGE "
    fldChar2 = OxmlElement("w:fldChar"); fldChar2.set(qn("w:fldCharType"), "separate")
    fldChar3 = OxmlElement("w:fldChar"); fldChar3.set(qn("w:fldCharType"), "end")
    fr._r.extend([fldChar1, instrText, fldChar2, fldChar3])

    # ── Helpers ──────────────────────────────────────────────────────────

    def para(text="", bold=False, size=12, align=WD_ALIGN_PARAGRAPH.LEFT,
             space_before=0, space_after=4, italic=False,
             line_sp=None, center=False):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else align
        pf = p.paragraph_format
        pf.space_before = Pt(space_before)
        pf.space_after  = Pt(space_after)
        if line_sp is not None:
            from docx.shared import Pt as _Pt
            from docx.oxml.ns import qn as _qn
            from docx.oxml import OxmlElement as _OE
            pPr = p._p.get_or_add_pPr()
            spacing = _OE("w:spacing")
            spacing.set(_qn("w:line"), str(int(line_sp * 240)))
            spacing.set(_qn("w:lineRule"), "auto")
            pPr.append(spacing)
        if text:
            run = p.add_run(text)
            run.font.name      = FONT
            run.font.size      = Pt(size)
            run.font.bold      = bold
            run.font.italic    = italic
            run.font.color.rgb = BLACK
        return p

    def para_inline(raw_text, size=12, base_bold=False, line_sp=None):
        """Add paragraph handling **bold** and *italic* inline markers."""
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(4)
        if line_sp is not None:
            from docx.oxml import OxmlElement as _OE
            from docx.oxml.ns import qn as _qn
            pPr = p._p.get_or_add_pPr()
            sp = _OE("w:spacing")
            sp.set(_qn("w:line"), str(int(line_sp * 240)))
            sp.set(_qn("w:lineRule"), "auto")
            pPr.append(sp)
        # split on **..** then *..*
        parts = re.split(r"(\*\*.*?\*\*|\*[^*]+\*)", raw_text)
        for part in parts:
            if not part:
                continue
            run = p.add_run()
            run.font.name  = FONT
            run.font.size  = Pt(size)
            run.font.color.rgb = BLACK
            if part.startswith("**") and part.endswith("**"):
                run.text       = part[2:-2]
                run.font.bold  = True
            elif part.startswith("*") and part.endswith("*"):
                run.text         = part[1:-1]
                run.font.italic  = True
            else:
                run.text  = part
                run.font.bold = base_bold
        return p

    def hr():
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after  = Pt(6)
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "000000")
        pBdr.append(bottom)
        pPr.append(pBdr)

    # ── Cover / Header ───────────────────────────────────────────────────
    if is_pleading:
        court_display = (court or "IN THE COMPETENT COURT").upper()
        para(court_display, bold=True, size=13, center=True,
             space_after=4, line_sp=1.5)
        hr()
        if petitioner or respondent:
            pet = petitioner or "PETITIONER / COMPLAINANT"
            res = respondent or "RESPONDENT / OPPOSITE PARTY"
            para(pet, bold=False, size=12, center=True, space_after=2, line_sp=1.5)
            para("…Petitioner / Plaintiff / Complainant", italic=True,
                 size=10, align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=2)
            para("VERSUS", bold=True, size=12, center=True, space_after=2, line_sp=1.0)
            para(res, bold=False, size=12, center=True, space_after=2, line_sp=1.5)
            para("…Respondent / Defendant / Accused", italic=True,
                 size=10, align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=6)
            hr()
        if case_no:
            para(f"Case No.: {case_no}", size=10, center=True, space_after=4)
        para(doc_label, bold=True, size=14, center=True, space_before=6, space_after=2)
        para(f"Dated: {date_display}", size=10, center=True, space_after=8)
        hr()
    else:
        para("VAKEEL DOST AI", bold=True, size=11, center=True, space_after=2)
        para(doc_label, bold=True, size=14, center=True, space_after=2)
        para(date_display, size=10, center=True, space_after=10)
        hr()

    # ── Body ─────────────────────────────────────────────────────────────
    body_ls = line_spacing
    lines = parse_lines(response)
    for ln in lines:
        t = ln["text"]
        ltype = ln["type"]
        plain = _strip_md_bold(t)

        if ltype == "blank":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
        elif ltype == "divider":
            hr()
        elif ltype == "h1":
            para(plain, bold=True, size=14, center=True,
                 space_before=10, space_after=4, line_sp=1.2)
        elif ltype == "h2":
            para(plain, bold=True, size=13, space_before=8, space_after=4, line_sp=1.2)
        elif ltype == "h3":
            para(plain, bold=True, size=12, space_before=5, space_after=3, line_sp=1.2)
        elif ltype == "section_heading":
            para(plain, bold=True, size=12, center=True,
                 space_before=10, space_after=4, line_sp=1.2)
        elif ltype == "bold_label":
            para(plain, bold=True, size=12, space_before=5, space_after=2, line_sp=1.2)
        elif ltype == "bullet":
            if re.search(r"\*\*|\*[^*]", t):
                p = para_inline("• " + t, size=12, line_sp=body_ls)
                p.paragraph_format.left_indent = Pt(18)
            else:
                para("• " + plain, size=12, space_before=1, space_after=2,
                     line_sp=body_ls)
        elif ltype == "numbered":
            if re.search(r"\*\*|\*[^*]", t):
                p = para_inline(t, size=12, line_sp=body_ls)
                p.paragraph_format.left_indent = Pt(20)
            else:
                para(plain, size=12, space_before=2, space_after=3, line_sp=body_ls)
        else:
            if re.search(r"\*\*|\*[^*]", t):
                para_inline(t, size=12, line_sp=body_ls)
            else:
                para(plain, size=12, space_before=0, space_after=3, line_sp=body_ls)

    # ── Sources appendix ─────────────────────────────────────────────────
    if sources:
        doc.add_page_break()
        para("CITED JUDGMENTS & AUTHORITIES", bold=True, size=13, center=True,
             space_after=6, line_sp=1.2)
        hr()
        for i, src in enumerate(sources, 1):
            case  = src.get("case_name", "Unknown")
            court_s = src.get("court", "")
            year_s  = src.get("year", "")
            url_s   = src.get("source_url", "")
            meta = " | ".join(x for x in [court_s, str(year_s) if year_s else ""] if x)
            para(f"{i}. {case}", bold=True, size=11, space_after=1, line_sp=1.2)
            if meta:
                para(f"   {meta}", italic=True, size=10, space_after=1, line_sp=1.0)
            if url_s:
                para(f"   {url_s}", italic=True, size=10, space_after=4, line_sp=1.0)

    # ── Disclaimer ───────────────────────────────────────────────────────
    doc.add_paragraph().paragraph_format.space_after = Pt(8)
    hr()
    para(
        "DISCLAIMER: This document was generated by Vakeel Dost AI. "
        "It must be reviewed and verified by the instructed advocate before use "
        "in any court proceeding. All citations and deadlines must be independently confirmed.",
        italic=True, size=8, center=True, space_after=0, line_sp=1.2,
    )

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


# ─── Conversation transcript export ─────────────────────────────────────────

def build_conversation_pdf(
    messages: list[dict],
    title: str = "Conversation Transcript",
    date_str: str = None,
) -> io.BytesIO:
    """Export a list of {role, content} dicts as a clean PDF transcript."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

    BLACK = colors.black
    W, H = A4
    date_display = date_str or datetime.now().strftime("%-d %B %Y")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=3.0 * cm, rightMargin=2.5 * cm,
        topMargin=2.5 * cm, bottomMargin=2.5 * cm,
        title=title, author="Vakeel Dost AI",
    )

    BLACK_TEXT = {"fontName": "Times-Roman", "textColor": BLACK}
    BLACK_BOLD = {**BLACK_TEXT, "fontName": "Times-Bold"}

    S = {
        "title":  ParagraphStyle("title",  fontSize=13, **BLACK_BOLD,
                                 alignment=1, leading=18, spaceAfter=3),
        "date":   ParagraphStyle("date",   fontSize=10, **BLACK_TEXT,
                                 alignment=1, leading=14, spaceAfter=8),
        "label":  ParagraphStyle("label",  fontSize=10, **BLACK_BOLD,
                                 leading=14, spaceAfter=1),
        "user":   ParagraphStyle("user",   fontSize=11, **BLACK_TEXT,
                                 leading=16, spaceAfter=4,
                                 leftIndent=14, firstLineIndent=0),
        "ai":     ParagraphStyle("ai",     fontSize=11, **BLACK_TEXT,
                                 leading=16, spaceAfter=6,
                                 leftIndent=14, firstLineIndent=0),
        "disclaimer": ParagraphStyle("disclaimer", fontSize=8,
                                     fontName="Times-Italic", textColor=BLACK,
                                     alignment=1, leading=11),
    }

    def hr():
        return HRFlowable(width="100%", thickness=0.5, color=BLACK,
                          spaceBefore=2, spaceAfter=4)

    def safe(t):
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        t = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", t)
        return t

    story = [
        Paragraph("VAKEEL DOST AI", S["title"]),
        Paragraph(title, S["title"]),
        Paragraph(date_display, S["date"]),
        hr(),
        Spacer(1, 0.2 * cm),
    ]

    for msg in messages:
        role = msg.get("role", "")
        content = msg.get("content", "")
        if role == "user":
            story.append(Paragraph("You:", S["label"]))
            for para_text in content.split("\n"):
                if para_text.strip():
                    story.append(Paragraph(safe(para_text.strip()), S["user"]))
            story.append(Spacer(1, 4))
        elif role in ("ai", "assistant"):
            story.append(Paragraph("Vakeel Dost AI:", S["label"]))
            lines = parse_lines(content)
            for ln in lines:
                t = safe(ln["text"])
                if ln["type"] == "blank":
                    story.append(Spacer(1, 3))
                elif ln["type"] == "divider":
                    story.append(hr())
                elif ln["type"] in ("h1", "h2", "h3", "section_heading", "bold_label"):
                    from reportlab.lib.styles import ParagraphStyle as PS
                    s2 = PS("lbl2", fontName="Times-Bold", textColor=BLACK,
                             fontSize=11, leading=16, leftIndent=14, spaceAfter=2)
                    story.append(Paragraph(t, s2))
                elif ln["type"] == "bullet":
                    story.append(Paragraph(f"• {t}", S["ai"]))
                elif ln["type"] == "numbered":
                    story.append(Paragraph(t, S["ai"]))
                else:
                    story.append(Paragraph(t, S["ai"]))
            story.append(hr())

    story.append(Spacer(1, 0.3 * cm))
    story.append(hr())
    story.append(Paragraph(
        "Generated by Vakeel Dost AI. All AI-generated content must be "
        "verified by a qualified advocate before reliance.",
        S["disclaimer"],
    ))

    def on_page(canvas, d):
        canvas.saveState()
        canvas.setFont("Times-Roman", 8)
        canvas.setFillColorRGB(0, 0, 0)
        canvas.drawCentredString(W / 2, 1.5 * cm, f"— Page {d.page} —")
        canvas.restoreState()

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    buf.seek(0)
    return buf


# ─── Citation extractor ──────────────────────────────────────────────────────

# Indian legal citation patterns
_CITATION_PATTERNS = [
    # (YYYY) X SCC Y  /  (YYYY) X SCR Y  /  (YYYY) X SSC Y
    re.compile(r"\(\d{4}\)\s+\d+\s+(?:SCC|SCR|SSC|SCWR|AIR SC|MLJ|Bom\w+|Cal\w+|Del\w+|Mad\w+|All\w+|Ker\w+)\s+\d+"),
    # AIR YYYY Court X
    re.compile(r"AIR\s+\d{4}\s+(?:SC|HP|Del|Bom|Cal|Mad|All|Ker|Raj|P&H|Gau|Ori|Pat|MP|Guj|Kar|AP|Tel|Jhar|Utt|Chh|Jha)\w*\s+\d+"),
    # MANU/XX/NNNN/YYYY
    re.compile(r"MANU/[A-Z]+/\d{4}/\d{4}"),
    # Case names: Word v. Word (YYYY) or Word vs Word
    re.compile(
        r"(?:[A-Z][a-zA-Z &'\.]+(?:Limited|Ltd\.?|Pvt\.?|Inc\.?)?)\s+"
        r"(?:v\.|vs\.?|versus)\s+"
        r"(?:[A-Z][a-zA-Z &'\.]+(?:Limited|Ltd\.?|Pvt\.?|Inc\.?)?)"
        r"(?:\s*\(\d{4}\))?",
        re.UNICODE,
    ),
    # Section references: S.XXX IPC / Section 302 IPC
    re.compile(
        r"(?:Section|Sec\.|S\.)\s*\d+(?:[A-Z])?"
        r"\s+(?:IPC|CrPC|BNSS|BNS|BSA|CPC|NI Act|HMA|PWDVA|MV Act|PC Act|NDPS|PMLA|IT Act)",
    ),
]


def extract_citations(text: str) -> list[dict]:
    """
    Extract all Indian legal citations from text.
    Returns list of {text, type, search_url}.
    """
    seen = set()
    results = []
    for pattern in _CITATION_PATTERNS:
        for m in pattern.finditer(text):
            hit = m.group(0).strip()
            if hit in seen or len(hit) < 8:
                continue
            seen.add(hit)
            # Determine type
            if "v." in hit or "vs" in hit or "versus" in hit:
                ctype = "case"
            elif hit.startswith("MANU"):
                ctype = "manupatra"
            elif hit.startswith("AIR"):
                ctype = "air"
            elif hit.startswith("Section") or hit.startswith("S.") or hit.startswith("Sec."):
                ctype = "provision"
            else:
                ctype = "reporter"
            # IndianKanoon search URL
            search_q = re.sub(r"\s+", "+", hit.strip())
            url = f"https://indiankanoon.org/search/?formInput={search_q}"
            results.append({"text": hit, "type": ctype, "search_url": url})

    return results
