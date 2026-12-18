from pathlib import Path

import pytest

from document_processing.document_processor import DocumentProcessor


def test_document_processor_coordinates_txt_processing(tmp_path: Path) -> None:
    path = tmp_path / "integracion_prueba.txt"
    path.write_text(
        "Primer párrafo.\n\nSegundo párrafo.",
        encoding="utf-8",
    )

    chunks = DocumentProcessor(1000, 150).process(str(path.resolve()))

    assert chunks
    assert chunks[0].file_path == str(path.resolve())
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert chunks[0].page is None
    assert chunks[0].slide is None
    assert chunks[0].section is None
    assert chunks[0].embedding is None
    chunks[0].validate()
    assert chunks[0].to_metadata()["file_path"] == str(path.resolve())


def test_document_processor_returns_no_chunks_for_empty_file(
    tmp_path: Path,
) -> None:
    path = tmp_path / "vacio.txt"
    path.write_bytes(b"")

    assert DocumentProcessor(1000, 150).process(str(path.resolve())) == []


def test_document_processor_rejects_unsupported_extension(
    tmp_path: Path,
) -> None:
    path = tmp_path / "documento.csv"
    path.write_text("valor", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported document extension"):
        DocumentProcessor(1000, 150).process(str(path.resolve()))


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [(0, 0), (1000, 1000), (1000, 1001)],
)
def test_document_processor_rejects_invalid_chunking(
    chunk_size: int,
    chunk_overlap: int,
) -> None:
    with pytest.raises(ValueError):
        DocumentProcessor(chunk_size, chunk_overlap)


@pytest.mark.parametrize("extension", [".pdf", ".docx", ".pptx"])
def test_document_processor_propagates_corrupt_document_errors(
    tmp_path: Path,
    extension: str,
) -> None:
    path = tmp_path / f"corrupto{extension}"
    path.write_bytes(b"not a valid document")

    with pytest.raises(Exception):
        DocumentProcessor().process(str(path.resolve()))
