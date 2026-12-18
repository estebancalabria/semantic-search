from pathlib import Path

from document_processing.markdown_processor import MarkdownProcessor


def test_markdown_extraction_preserves_sections(tmp_path: Path) -> None:
    path = tmp_path / "guia_prueba.md"
    path.write_text(
        "# Introducción\n\n"
        "La búsqueda **semántica** recupera información por significado.\n\n"
        "## Instalación\n\n"
        "1. Crear un entorno virtual.\n"
        "2. Instalar el paquete.\n",
        encoding="utf-8",
    )

    extracted = MarkdownProcessor().extract(str(path.resolve()))

    assert extracted == [
        {
            "text": (
                "Introducción\n"
                "La búsqueda semántica recupera información por significado."
            ),
            "section": "Introducción",
        },
        {
            "text": (
                "Instalación\n"
                "Crear un entorno virtual.\n"
                "Instalar el paquete."
            ),
            "section": "Instalación",
        },
    ]
