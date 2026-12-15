import io
import re
from datetime import datetime

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.configuration.models import Institution

WINE = "7F1D2D"
RED = "A83243"
IVORY = "F4E9E8"
GRAPHITE = "202938"


def excel_response(title, subtitle, headers, rows, filename):
    inst = Institution.get()
    wb = Workbook()
    ws = wb.active
    ws.title = re.sub(r'[\[\]:*?/\\]', '-', title)[:31]
    ncol = max(len(headers), 2)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    ws["A1"] = f"{inst.full_name.upper()} — {inst.locality}, {inst.province}, {inst.department}"
    ws["A1"].font = Font(bold=True, size=13, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor=WINE)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 24
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
    ws["A2"] = title + (f" · {subtitle}" if subtitle else "") + f" · {datetime.now():%d/%m/%Y %H:%M}"
    ws["A2"].font = Font(italic=True, color=GRAPHITE)
    ws["A2"].alignment = Alignment(horizontal="center")
    thin = Side(style="thin", color="D9C9C7")
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=RED)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    for r, row in enumerate(rows, 5):
        for c, v in enumerate(row, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.border = Border(top=thin, bottom=thin, left=thin, right=thin)
            if (r % 2) == 0:
                cell.fill = PatternFill("solid", fgColor=IVORY)
    for c in range(1, len(headers) + 1):
        width = max([len(str(headers[c - 1]))] + [len(str(r[c - 1])) for r in rows if c - 1 < len(r)] + [8])
        ws.column_dimensions[get_column_letter(c)].width = min(width + 3, 60)
    if rows:
        ws.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{4 + len(rows)}"
    ws.freeze_panes = "A5"
    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(),
                        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    resp["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    return resp


class _Numbered(canvas.Canvas):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for st in self._saved:
            self.__dict__.update(st)
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#" + GRAPHITE))
            w, _ = self._pagesize
            self.drawRightString(w - 1.5 * cm, 1.0 * cm, f"Página {self._pageNumber} de {total}")
            super().showPage()
        super().save()


def _header_footer(inst, title):
    def draw(c, doc):
        w, h = doc.pagesize
        c.saveState()
        c.setFillColor(colors.HexColor("#" + WINE))
        c.rect(0, h - 1.9 * cm, w, 1.9 * cm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(1.5 * cm, h - 1.15 * cm, f"{inst.full_name.upper()}")
        c.setFont("Helvetica", 8.5)
        c.drawString(1.5 * cm, h - 1.6 * cm, f"{inst.level} · {inst.locality}, {inst.province}, {inst.department}")
        c.setFillColor(colors.HexColor("#" + RED))
        c.rect(0, h - 2.0 * cm, w, 0.1 * cm, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#" + GRAPHITE))
        c.setFont("Helvetica", 7.5)
        c.drawString(1.5 * cm, 1.0 * cm, "Sistema académico independiente — no es SIAGIE ni plataforma oficial del MINEDU")
        c.restoreState()
    return draw


def pdf_response(title, subtitle, headers, rows, filename, wide=None):
    inst = Institution.get()
    wide = len(headers) > 6 if wide is None else wide
    ps = landscape(A4) if wide else A4
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=ps, leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=2.6 * cm,
                            bottomMargin=1.6 * cm, title=title)
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], textColor=colors.HexColor("#" + WINE), fontSize=15, spaceAfter=2)
    sub = ParagraphStyle("sub", parent=ss["Normal"], textColor=colors.HexColor("#" + GRAPHITE), fontSize=8.5)
    cellst = ParagraphStyle("cell", parent=ss["Normal"], fontSize=8, leading=9.5)
    story = [Paragraph(title, h1)]
    story.append(Paragraph((subtitle + " · " if subtitle else "") + f"Emitido: {datetime.now():%d/%m/%Y %H:%M}", sub))
    story.append(Spacer(1, 0.4 * cm))
    data = [[Paragraph(f"<b>{h}</b>", ParagraphStyle("th", parent=cellst, textColor=colors.white)) for h in headers]]
    for r in rows:
        data.append([Paragraph(str(v if v is not None else ""), cellst) for v in r])
    if not rows:
        data.append([Paragraph("Sin registros para los filtros seleccionados.", cellst)] + [""] * (len(headers) - 1))
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#" + RED)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#" + IVORY)]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D9C9C7")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t)
    hf = _header_footer(inst, title)
    doc.build(story, onFirstPage=hf, onLaterPages=hf, canvasmaker=_Numbered)
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{filename}.pdf"'
    return resp


def ficha_pdf(title, blocks, filename):
    """Ficha individual: blocks = [(subtítulo, [(etiqueta, valor), ...]), ...]"""
    inst = Institution.get()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=2.8 * cm,
                            bottomMargin=1.8 * cm, title=title)
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], textColor=colors.HexColor("#" + WINE), fontSize=16)
    h2 = ParagraphStyle("h2", parent=ss["Heading3"], textColor=colors.HexColor("#" + RED), spaceBefore=10)
    cell = ParagraphStyle("c", parent=ss["Normal"], fontSize=9.5, leading=12)
    story = [Paragraph(title, h1)]
    for name, pairs in blocks:
        story.append(Paragraph(name, h2))
        t = Table([[Paragraph(f"<b>{k}</b>", cell), Paragraph(str(v or "—"), cell)] for k, v in pairs],
                  colWidths=[5.2 * cm, 11.2 * cm])
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D9C9C7")),
                               ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#" + IVORY)),
                               ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        story.append(t)
    story += [Spacer(1, 2.2 * cm), Paragraph("______________________________&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;______________________________", cell),
              Paragraph("Firma del apoderado&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Dirección / Secretaría", cell)]
    hf = _header_footer(inst, title)
    doc.build(story, onFirstPage=hf, onLaterPages=hf, canvasmaker=_Numbered)
    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="{filename}.pdf"'
    return resp
