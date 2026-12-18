from pathlib import Path

from docx import Document

from document_processing.docx_processor import DocxProcessor


def test_docx_extraction_preserves_content_order(tmp_path: Path) -> None:
    path = tmp_path / "documento_prueba.docx"
    first_paragraph = (
        "El aprendizaje automático permite identificar patrones en conjuntos de "
        "datos y construir modelos predictivos."
    )
    second_paragraph = (
        "Las bases de datos vectoriales permiten recuperar documentos mediante "
        "búsquedas por similitud semántica."
    )
    expected = [
        first_paragraph,
        "Concepto",
        "Descripción",
        "Embeddings",
        "Representaciones vectoriales de información textual.",
        second_paragraph,
    ]
    document = Document()
    document.add_paragraph(first_paragraph)
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Concepto"
    table.cell(0, 1).text = "Descripción"
    table.cell(1, 0).text = "Embeddings"
    table.cell(1, 1).text = (
        "Representaciones vectoriales de información textual."
    )
    document.add_paragraph(second_paragraph)
    document.save(path)

    extracted = DocxProcessor().extract(str(path.resolve()))
    actual = [str(unit["text"]) for unit in extracted]

    assert actual == expected
    assert all(actual.count(value) == 1 for value in expected)
