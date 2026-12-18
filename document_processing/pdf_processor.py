from pathlib import Path

import pymupdf


class PdfProcessor:
    def extract(self, path: str) -> list[dict[str, object]]:
        units: list[dict[str, object]] = []
        with pymupdf.open(Path(path)) as document:
            for page_index, page in enumerate(document, start=1):
                units.append(
                    {
                        "text": page.get_text("text").strip(),
                        "page": page_index,
                    }
                )
        return units
