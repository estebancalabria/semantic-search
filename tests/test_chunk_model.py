from pathlib import Path

import pytest

from models.chunk_model import ChunkModel


def test_chunk_model_serializes_engine_independent_values(tmp_path: Path) -> None:
    file_path = (tmp_path / "document.pdf").resolve()
    chunk = ChunkModel(
        id="chunk-0",
        file_path=str(file_path),
        text="Semantic search content",
        chunk_index=0,
        page=2,
        slide=None,
        embedding=[0.1, -0.2, 0.3],
    )

    assert chunk.to_metadata() == {
        "file_path": str(file_path),
        "chunk_index": 0,
        "page": 2,
    }
    assert chunk.to_document() == "Semantic search content"


def test_chunk_model_allows_missing_embedding_and_serializes_section(
    tmp_path: Path,
) -> None:
    chunk = ChunkModel(
        id="chunk-0",
        file_path=str((tmp_path / "document.md").resolve()),
        text="Semantic search content",
        chunk_index=0,
        page=None,
        slide=None,
        section="Introducción",
    )

    chunk.validate()

    assert chunk.embedding is None
    assert chunk.to_metadata() == {
        "file_path": chunk.file_path,
        "chunk_index": 0,
        "section": "Introducción",
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("id", ""),
        ("text", "  "),
        ("chunk_index", -1),
        ("page", 0),
        ("slide", -1),
        ("embedding", []),
        ("embedding", [float("nan")]),
        ("section", ""),
        ("section", "   "),
    ],
)
def test_chunk_model_rejects_invalid_values(
    tmp_path: Path,
    field: str,
    value: object,
) -> None:
    chunk = ChunkModel(
        id="chunk-0",
        file_path=str((tmp_path / "document.txt").resolve()),
        text="content",
        chunk_index=0,
        page=None,
        slide=None,
        embedding=[0.1],
    )
    setattr(chunk, field, value)

    with pytest.raises(ValueError):
        chunk.validate()
