from pathlib import Path

from docx import Document
from docx.document import Document as DocumentType
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph


class DocxProcessor:
    def extract(self, path: str) -> list[dict[str, object]]:
        document: DocumentType = Document(Path(path))
        units: list[dict[str, object]] = []

        for child in document.element.body.iterchildren():
            if isinstance(child, CT_P):
                units.append({"text": Paragraph(child, document).text})
            elif isinstance(child, CT_Tbl):
                table = Table(child, document)
                for row in table.rows:
                    for cell in row.cells:
                        units.append({"text": cell.text})

        return units
