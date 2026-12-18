from pathlib import Path

import pymupdf
from reportlab.pdfgen import canvas

from document_processing.pdf_processor import PdfProcessor


def test_pdf_extraction_preserves_pages(tmp_path: Path) -> None:
    path = tmp_path / "documento_prueba.pdf"
    page_texts = [
        "La inteligencia artificial permite desarrollar sistemas capaces de realizar tareas que normalmente requieren inteligencia humana.",
        "El aprendizaje automático utiliza algoritmos para identificar patrones y relaciones en conjuntos de datos.",
        "Las bases de datos vectoriales permiten recuperar información mediante comparaciones de similitud semántica.",
    ]
    pdf = canvas.Canvas(str(path))
    for text in page_texts:
        pdf.setFont("Helvetica", 8)
        pdf.drawString(36, 800, text)
        pdf.showPage()
    pdf.save()

    with pymupdf.open(path) as document:
        assert len(document) == 3

    extracted = PdfProcessor().extract(str(path.resolve()))

    assert len(extracted) == 3
    assert [unit["text"] for unit in extracted] == page_texts
    assert [unit["page"] for unit in extracted] == [1, 2, 3]
