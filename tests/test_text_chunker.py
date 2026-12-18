from pathlib import Path

from document_processing.text_chunker import TextChunker


def test_chunking_with_overlap(tmp_path: Path) -> None:
    path = tmp_path / "chunk_test.txt"
    text = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 116)[:3000]
    path.write_text(text, encoding="utf-8")
    source = {"file_path": str(path.resolve())}

    chunks = TextChunker(1000, 150).split(path.read_text("utf-8"), source)

    assert len(text) == 3000
    assert len(chunks) == 4
    assert [len(chunk.text) for chunk in chunks] == [1000, 1000, 1000, 450]
    assert [chunk.text for chunk in chunks] == [
        text[0:1000],
        text[850:1850],
        text[1700:2700],
        text[2550:3000],
    ]
    assert all(
        previous.text[-150:] == following.text[:150]
        for previous, following in zip(chunks, chunks[1:])
    )
    reconstructed = chunks[0].text + "".join(
        chunk.text[150:] for chunk in chunks[1:]
    )
    assert reconstructed == text
    assert [chunk.chunk_index for chunk in chunks] == [0, 1, 2, 3]


def test_chunking_prefers_boundaries_and_preserves_section(
    tmp_path: Path,
) -> None:
    text = (
        "Primer párrafo. Continúa una idea breve.\n\n"
        "Segundo párrafo. La explicación mantiene sentido."
    )
    source = {
        "file_path": str((tmp_path / "documento.md").resolve()),
        "section": "Contenido",
    }

    chunks = TextChunker(50, 10).split(text, source)

    assert chunks
    assert all(len(chunk.text) <= 50 for chunk in chunks)
    assert all(chunk.section == "Contenido" for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert chunks[0].text.endswith("\n\n")
    assert len({chunk.id for chunk in chunks}) == len(chunks)


def test_chunking_does_not_overlap_between_units(tmp_path: Path) -> None:
    file_path = str((tmp_path / "documento.pdf").resolve())
    chunker = TextChunker(1000, 150)

    first = chunker.split(
        "A" * 900,
        {"file_path": file_path, "page": 1},
    )
    second = chunker.split(
        "B" * 900,
        {"file_path": file_path, "page": 2, "chunk_index_start": len(first)},
    )
    chunks = first + second

    assert len(chunks) == 2
    assert [chunk.text for chunk in chunks] == ["A" * 900, "B" * 900]
    assert [chunk.page for chunk in chunks] == [1, 2]
    assert [chunk.chunk_index for chunk in chunks] == [0, 1]


def test_chunk_identifiers_are_deterministic(tmp_path: Path) -> None:
    file_path = str((tmp_path / "documento.txt").resolve())
    chunker = TextChunker(1000, 150)

    first = chunker.split("contenido", {"file_path": file_path})[0]
    repeated = chunker.split("contenido diferente", {"file_path": file_path})[0]
    second_index = chunker.split(
        "contenido",
        {"file_path": file_path, "chunk_index_start": 1},
    )[0]

    assert first.id == repeated.id
    assert first.id != second_index.id
