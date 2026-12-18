from pathlib import Path

from pptx import Presentation


class PptxProcessor:
    def extract(self, path: str) -> list[dict[str, object]]:
        presentation = Presentation(Path(path))
        units: list[dict[str, object]] = []

        for slide_number, slide in enumerate(presentation.slides, start=1):
            text_parts: list[str] = []
            for shape in slide.shapes:
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        for cell in row.cells:
                            if cell.text:
                                text_parts.append(cell.text)
                elif getattr(shape, "has_text_frame", False) and shape.text:
                    text_parts.append(shape.text)

            units.append(
                {
                    "text": "\n".join(text_parts),
                    "slide": slide_number,
                }
            )

        return units
