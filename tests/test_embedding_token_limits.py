from pathlib import Path

import pytest

from config import Config
from document_processing.text_chunker import TextChunker
from embedding_model import EmbeddingModel


@pytest.fixture(scope="module")
def embedding_model() -> EmbeddingModel:
    return EmbeddingModel(Config.DEFAULT_MODEL)


def _text_with_token_count(
    model: EmbeddingModel,
    target: int,
) -> str:
    low = 1
    high = target * 2
    candidate = ""
    while low <= high:
        count = (low + high) // 2
        text = " ".join(["información"] * count)
        measured = model.count_tokens(text, input_type="passage")
        if measured == target:
            return text
        if measured < target:
            low = count + 1
        else:
            high = count - 1
        candidate = text
    raise AssertionError(
        f"Could not construct a passage with {target} tokens; last={candidate!r}"
    )


def test_accepts_exact_token_limit_without_truncation(
    embedding_model: EmbeddingModel,
) -> None:
    text = _text_with_token_count(embedding_model, 512)

    assert embedding_model.count_tokens(text, input_type="passage") == 512
    assert len(embedding_model.encode(text, input_type="passage")) == 384


def test_rejects_input_above_token_limit(
    embedding_model: EmbeddingModel,
) -> None:
    text = _text_with_token_count(embedding_model, 512) + " información"

    with pytest.raises(ValueError, match="512"):
        embedding_model.encode(text, input_type="passage")


def test_token_aware_split_preserves_content_overlap_and_metadata(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    text = ("文 " * 1_200).rstrip()
    path = str((tmp_path / "documento.pdf").resolve())

    chunks = TextChunker(1000, 150).split(
        text,
        {
            "file_path": path,
            "page": 3,
            "chunk_index_start": 7,
        },
        token_counter=embedding_model.count_tokens,
        max_tokens=embedding_model.get_max_tokens(),
    )

    assert len(chunks) > 1
    assert all(
        embedding_model.count_tokens(chunk.text, input_type="passage") <= 512
        for chunk in chunks
    )
    assert [chunk.chunk_index for chunk in chunks] == list(
        range(7, 7 + len(chunks))
    )
    assert all(chunk.page == 3 for chunk in chunks)
    assert all(chunk.file_path == path for chunk in chunks)
    assert len({chunk.id for chunk in chunks}) == len(chunks)
    reconstructed = chunks[0].text + "".join(
        chunk.text[150:] for chunk in chunks[1:]
    )
    assert reconstructed == text
