from pathlib import Path
from typing import Protocol

from config import Config
from document_processing.docx_processor import DocxProcessor
from document_processing.markdown_processor import MarkdownProcessor
from document_processing.pdf_processor import PdfProcessor
from document_processing.pptx_processor import PptxProcessor
from document_processing.text_chunker import TextChunker
from document_processing.text_cleaner import TextCleaner
from document_processing.txt_processor import TxtProcessor
from file_system import FileSystem
from models.chunk_model import ChunkModel


class Extractor(Protocol):
    def extract(self, path: str) -> list[dict[str, object]]: ...


class DocumentProcessor:
    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
        config: Config | None = None,
    ) -> None:
        self._config = config or Config()
        self._file_system = FileSystem(self._config)
        configured_size = (
            self._config.get_chunk_size() if chunk_size is None else chunk_size
        )
        configured_overlap = (
            self._config.get_chunk_overlap()
            if chunk_overlap is None
            else chunk_overlap
        )
        self._cleaner = TextCleaner()
        self._chunker = TextChunker(configured_size, configured_overlap)
        self._processors: dict[str, Extractor] = {
            ".pdf": PdfProcessor(),
            ".docx": DocxProcessor(),
            ".pptx": PptxProcessor(),
            ".md": MarkdownProcessor(),
            ".txt": TxtProcessor(),
        }

    def process(self, path: str) -> list[ChunkModel]:
        normalized_path = Path(path).expanduser().resolve()
        if not self._file_system.exists(normalized_path):
            raise FileNotFoundError(str(normalized_path))
        extension = normalized_path.suffix.lower()
        processor = self._get_processor(extension)
        units = processor.extract(str(normalized_path))
        chunks: list[ChunkModel] = []

        for unit in units:
            text = self._cleaner.clean(str(unit.get("text", "")))
            if not text:
                continue

            source_metadata: dict[str, object] = {
                "file_path": str(normalized_path),
                "chunk_index_start": len(chunks),
            }
            for key in ("page", "slide", "section"):
                value = unit.get(key)
                if value is not None:
                    source_metadata[key] = value

            chunks.extend(self._chunker.split(text, source_metadata))

        return chunks

    def _get_processor(self, extension: str) -> Extractor:
        normalized_extension = extension.lower()
        if normalized_extension and not normalized_extension.startswith("."):
            normalized_extension = f".{normalized_extension}"
        try:
            return self._processors[normalized_extension]
        except KeyError as error:
            raise ValueError(
                f"Unsupported document extension: {normalized_extension or extension}"
            ) from error

