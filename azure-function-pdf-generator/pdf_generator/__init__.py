from io import BytesIO
import logging

import azure.functions as func
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _write_text_page(pdf_canvas, lines, page_width, page_height):
    text = pdf_canvas.beginText(40, page_height - 50)
    text.setFont("Helvetica", 10)

    for line in lines:
        text.textLine(line)

        if text.getY() < 50:
            pdf_canvas.drawText(text)
            pdf_canvas.showPage()
            text = pdf_canvas.beginText(40, page_height - 50)
            text.setFont("Helvetica", 10)

    pdf_canvas.drawText(text)


def _wrap_lines(content, max_chars=100):
    wrapped = []

    for original_line in content.splitlines():
        line = original_line.rstrip()

        if not line:
            wrapped.append("")
            continue

        while line:
            wrapped.append(line[:max_chars])
            line = line[max_chars:]

    return wrapped or [""]


def main(inputblob: func.InputStream, outputblob: func.Out[bytes]) -> None:
    logging.info("Generating PDF from blob: %s", inputblob.name)

    content = inputblob.read().decode("utf-8", errors="replace")
    pdf_buffer = BytesIO()

    pdf = canvas.Canvas(pdf_buffer, pagesize=A4)
    page_width, page_height = A4
    _write_text_page(pdf, _wrap_lines(content), page_width, page_height)
    pdf.save()

    outputblob.set(pdf_buffer.getvalue())
