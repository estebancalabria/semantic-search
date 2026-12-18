from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

from document_processing.pptx_processor import PptxProcessor


def test_pptx_extraction_preserves_slide_numbers_and_order(tmp_path: Path) -> None:
    path = tmp_path / "presentacion_prueba.pptx"
    presentation = Presentation()
    slide_layout = presentation.slide_layouts[6]
    expected = [
        [
            "Arquitectura",
            "Los servicios independientes intercambian mensajes.",
        ],
        [
            "Persistencia",
            "La base de datos almacena documentos indexados.",
        ],
    ]

    for texts in expected:
        slide = presentation.slides.add_slide(slide_layout)
        for index, text in enumerate(texts):
            box = slide.shapes.add_textbox(
                Inches(1),
                Inches(1 + index),
                Inches(6),
                Inches(0.5),
            )
            box.text = text
    presentation.save(path)

    extracted = PptxProcessor().extract(str(path.resolve()))

    assert len(extracted) == 2
    assert extracted[0]["text"] == "\n".join(expected[0])
    assert extracted[1]["text"] == "\n".join(expected[1])
    assert [unit["slide"] for unit in extracted] == [1, 2]
