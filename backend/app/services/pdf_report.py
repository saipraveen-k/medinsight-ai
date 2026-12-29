"""A two-minute summary to take to an appointment."""

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.medical import Analysis, LabResult
from app.services.scorer import is_outside

INK, MUTED, RULE, ALERT = (colors.HexColor(c) for c in ("#16232b", "#5b6b75", "#d5dde1", "#b3361e"))
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8, leading=11, textColor=MUTED)
TITLE = ParagraphStyle("title", parent=BODY, fontName="Helvetica-Bold", fontSize=19, leading=24)
HEAD = ParagraphStyle("head", parent=BODY, fontName="Helvetica-Bold", fontSize=11.5, leading=16, spaceBefore=12, spaceAfter=4)
FLAG = ParagraphStyle("flag", parent=BODY, fontName="Helvetica-Bold", textColor=ALERT)


def build_report(analysis: Analysis) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title="MedInsight summary", author="MedInsight AI",
    )
    notes = analysis.insights
    story = [
        Paragraph("MedInsight AI &nbsp;·&nbsp; " + analysis.created_at[:10], SMALL),
        Spacer(1, 4),
        Paragraph(_text(notes.headline), TITLE),
        Spacer(1, 4),
        Paragraph(_text(notes.summary), BODY),
        Paragraph(f"<b>Next step:</b> {_text(notes.next_step)}", BODY),
        Paragraph("Results", HEAD),
        _table(sorted(analysis.results, key=lambda r: (not is_outside(r), -r.points))),
    ]
    outside = [r for r in analysis.results if is_outside(r)]
    if outside:
        story.append(Paragraph("What the flagged results can mean", HEAD))
        story += [Paragraph(f"<b>{_text(r.name)}.</b> {_text(r.about)} {_text(r.meaning)}", BODY) for r in outside]
    story.append(Paragraph("Questions to ask", HEAD))
    story += [Paragraph(f"\u2022 {_text(q)}", BODY) for q in notes.questions]
    story += [Spacer(1, 12), Paragraph(_text(notes.disclaimer), SMALL)]
    doc.build(story)
    return buffer.getvalue()


def _table(results: list[LabResult]) -> Table:
    rows = [[Paragraph(h, SMALL) for h in ("Test", "Result", "Range", "Status")]]
    for r in results:
        rows.append([
            Paragraph(_text(r.name), BODY),
            Paragraph(_text(f"{r.qualifier or ''}{r.value:g} {r.unit}"), BODY),
            Paragraph(_text(_range(r)), BODY),
            Paragraph(r.status.value.capitalize(), FLAG if is_outside(r) else BODY),
        ])
    table = Table(rows, colWidths=[62 * mm, 42 * mm, 42 * mm, 28 * mm], repeatRows=1)
    table.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE), ("LEFTPADDING", (0, 0), (0, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return table


def _range(r: LabResult) -> str:
    if r.range_min is not None and r.range_max is not None:
        text = f"{r.range_min:g} to {r.range_max:g}"
    elif r.range_max is not None:
        text = f"up to {r.range_max:g}"
    elif r.range_min is not None:
        text = f"{r.range_min:g} or more"
    else:
        return "Not given"
    return text + (" (typical)" if r.range_source.value == "typical" else "")


def _text(value: str) -> str:
    # The built-in PDF fonts are Latin-1 only.
    for old, new in {"\u201c": '"', "\u201d": '"', "\u2019": "'", "\u03bc": "\u00b5"}.items():
        value = value.replace(old, new)
    return escape(value)
