"""
app/exports.py
==============
CSV and PDF files. CSV uses the ORIGINAL reports.csv_export. The PDF reuses the original table styling and
adds what the web version requires: formulas, the recorded readings and the graphs (original reports.plots).
"""
import io
import tempfile
from pathlib import Path

from matplotlib.figure import Figure
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer

from app.content import FORMULAS, LIMITS, NOTICE
from reports.csv_export import READING_COLUMNS, export_readings_to_csv, export_result_to_csv
from reports.formatting import input_rows, key_rows, tap_table
from reports.pdf_report import PDF_TAP_COLUMNS, _table
from reports.plots import draw_calibration, draw_result_graphs


def result_csv_bytes(result) -> bytes:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "experiment.csv"
        export_result_to_csv(result, path)
        return path.read_bytes()


def readings_csv_bytes(rows) -> bytes:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "readings.csv"
        export_readings_to_csv(rows, path)
        return path.read_bytes()


def _png(figure) -> io.BytesIO:
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=130)
    buffer.seek(0)
    return buffer


def calibration_points(rows):
    pts = []
    for r in rows:
        try:
            dh = float(r[7]); q = float(r[4])
        except (ValueError, IndexError):
            continue
        if dh > 0:
            pts.append((dh ** 0.5, q, r[1] if len(r) > 1 else ""))
    return pts


def pdf_bytes(result, readings) -> bytes:
    styles = getSampleStyleSheet()
    small = ParagraphStyle("small", parent=styles["BodyText"], fontSize=8, leading=10)
    story = [Paragraph("Virtual Venturi Meter Laboratory - Report", styles["Title"]),
             Paragraph("Run time: " + result["run_time"] + ". " + NOTICE + " All values are model predictions.", small),
             Spacer(1, 6), Paragraph("1. What is happening", styles["Heading2"])]
    for line in result["story"]:
        story.append(Paragraph(line, small))
    story += [Paragraph("2. Geometry and operating conditions (inputs)", styles["Heading2"]),
              _table([["Quantity", "Value", "Unit"]] + [list(r) for r in input_rows(result)], [65 * mm, 80 * mm, 30 * mm]),
              Paragraph("3. Formulas used", styles["Heading2"]),
              _table([["Quantity", "Formula"]] + [[Paragraph(a, small), Paragraph(b, small)] for a, b in FORMULAS], [45 * mm, 130 * mm]),
              Paragraph("4. Key results", styles["Heading2"]),
              _table([["Quantity", "Value", "Unit"]] + [list(r) for r in key_rows(result)], [85 * mm, 60 * mm, 30 * mm]),
              Paragraph("5. Tapping points (P1 to P7)", styles["Heading2"])]
    headers, rows = tap_table(result)
    keep = [headers.index(name) for name in PDF_TAP_COLUMNS]
    story.append(_table([[headers[i] for i in keep]] + [[row[i] for i in keep] for row in rows]))
    story.append(Paragraph("6. Validity of Bernoulli's equation", styles["Heading2"]))
    story.append(_table([["Check", "Status", "Detail"]] + [[Paragraph(n, small), s, Paragraph(d, small)]
                                                          for n, s, d in result["bernoulli"]], [55 * mm, 22 * mm, 98 * mm]))
    story.append(Paragraph("7. Warnings and limits of the model", styles["Heading2"]))
    for warning in (result["warnings"] or ["No warnings for this run."]):
        story.append(Paragraph("- " + warning, small))
    for limit in LIMITS:
        story.append(Paragraph("- " + limit, small))

    figure = Figure(figsize=(9, 7))
    draw_result_graphs(figure, result)
    story += [PageBreak(), Paragraph("8. Graphs", styles["Heading2"]), Image(_png(figure), width=180 * mm, height=140 * mm)]

    if readings:
        story += [PageBreak(), Paragraph("9. Recorded readings", styles["Heading2"]),
                  _table([READING_COLUMNS] + [[Paragraph(c, small) for c in r] for r in readings])]
        points = calibration_points(readings)
        if points:
            cal = Figure(figsize=(6.5, 3.6))
            draw_calibration(cal, points)
            story += [Spacer(1, 8), Image(_png(cal), width=150 * mm, height=83 * mm)]
    out = io.BytesIO()
    SimpleDocTemplate(out, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm,
                      bottomMargin=15 * mm, title="Virtual Venturi Laboratory report").build(story)
    return out.getvalue()
