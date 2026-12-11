"""
reports/pdf_report.py
=====================
WHAT THIS FILE DOES
  Builds a readable PDF report (reportlab): inputs, key results, tap table, Bernoulli validity,
  warnings, the plain-language explanation and the graphs.
"""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from reports.formatting import input_rows, key_rows, tap_table

PDF_TAP_COLUMNS = ["Tap", "x [mm]", "V [m/s]", "Re [-]", "Darcy f [-]", "P ideal [kPa g]", "P actual [kPa g]", "Head actual [mm]"]


def _table(data, widths=None):
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b57")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return table


def build_pdf_report(result, file_path, graph_image_path=None):
    styles = getSampleStyleSheet()
    small = ParagraphStyle("small", parent=styles["BodyText"], fontSize=8, leading=10)
    story = [Paragraph("Virtual Venturi Meter Laboratory - Report", styles["Title"]),
             Paragraph("Run time: " + result["run_time"] + ". All values are model predictions, not physical measurements.", small),
             Spacer(1, 6), Paragraph("1. What is happening", styles["Heading2"])]
    for line in result["story"]:
        story.append(Paragraph(line, small))
    story += [Paragraph("2. Geometry and operating conditions", styles["Heading2"]),
              _table([["Quantity", "Value", "Unit"]] + [list(r) for r in input_rows(result)], [65 * mm, 80 * mm, 30 * mm]),
              Paragraph("3. Key results", styles["Heading2"]),
              _table([["Quantity", "Value", "Unit"]] + [list(r) for r in key_rows(result)], [85 * mm, 60 * mm, 30 * mm]),
              Paragraph("4. Tapping points", styles["Heading2"])]
    headers, rows = tap_table(result)
    keep = [headers.index(name) for name in PDF_TAP_COLUMNS]
    story.append(_table([[headers[i] for i in keep]] + [[row[i] for i in keep] for row in rows]))
    story.append(Paragraph("5. Validity of Bernoulli's equation", styles["Heading2"]))
    story.append(_table([["Check", "Status", "Detail"]] + [[Paragraph(n, small), s, Paragraph(d, small)]
                                                          for n, s, d in result["bernoulli"]], [55 * mm, 22 * mm, 98 * mm]))
    story.append(Paragraph("6. Warnings", styles["Heading2"]))
    for warning in (result["warnings"] or ["No warnings for this run."]):
        story.append(Paragraph("- " + warning, small))
    if graph_image_path:
        story += [PageBreak(), Paragraph("7. Graphs", styles["Heading2"]), Image(graph_image_path, width=180 * mm, height=140 * mm)]
    SimpleDocTemplate(str(file_path), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm,
                      bottomMargin=15 * mm, title="Virtual Venturi Laboratory report").build(story)
