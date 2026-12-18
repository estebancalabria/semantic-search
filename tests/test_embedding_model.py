import math

import pytest

from config import Config
from embedding_model import EmbeddingModel


@pytest.fixture(scope="module")
def embedding_model() -> EmbeddingModel:
    return EmbeddingModel(Config.DEFAULT_MODEL)


def test_loads_default_model_with_expected_dimensions(
    embedding_model: EmbeddingModel,
) -> None:
    assert embedding_model.get_dimension() == 384
    assert embedding_model.get_max_tokens() == 512


def test_encode_generates_normalized_vector(
    embedding_model: EmbeddingModel,
) -> None:
    vector = embedding_model.encode(
        "¿Cómo se protegen las cuentas de accesos no autorizados?"
    )

    assert len(vector) == 384
    assert all(math.isfinite(value) for value in vector)
    assert math.sqrt(sum(value * value for value in vector)) == pytest.approx(
        1.0, rel=1e-5
    )


def test_query_and_passage_embeddings_are_different(
    embedding_model: EmbeddingModel,
) -> None:
    text = "La autenticación multifactor protege las cuentas."

    query = embedding_model.encode(text, input_type="query")
    passage = embedding_model.encode(text, input_type="passage")

    assert query != passage
    assert len(query) == len(passage) == 384


def test_encode_batch_preserves_order_and_matches_single_encoding(
    embedding_model: EmbeddingModel,
) -> None:
    texts = [
        "El aprendizaje automático identifica patrones en datos.",
        "La autenticación multifactor agrega una capa de protección.",
        "Los routers conectan redes diferentes.",
    ]

    vectors = embedding_model.encode_batch(texts)
    singles = [
        embedding_model.encode(text, input_type="passage") for text in texts
    ]

    assert len(vectors) == 3
    assert all(len(vector) == 384 for vector in vectors)
    assert all(
        math.sqrt(sum(value * value for value in vector))
        == pytest.approx(1.0, rel=1e-5)
        for vector in vectors
    )
    assert all(
        vector == pytest.approx(single, rel=1e-5, abs=1e-6)
        for vector, single in zip(vectors, singles)
    )


def test_encode_rejects_invalid_input_type(
    embedding_model: EmbeddingModel,
) -> None:
    with pytest.raises(ValueError, match="input_type"):
        embedding_model.encode("contenido", input_type="document")


def test_encode_rejects_empty_input(embedding_model: EmbeddingModel) -> None:
    with pytest.raises(ValueError, match="text"):
        embedding_model.encode("  ")
    with pytest.raises(ValueError, match="text"):
        embedding_model.encode_batch(["contenido", ""])


def test_encode_batch_accepts_empty_batch(
    embedding_model: EmbeddingModel,
) -> None:
    assert embedding_model.encode_batch([]) == []


def test_embedding_model_rejects_empty_name() -> None:
    with pytest.raises(ValueError, match="model_name"):
        EmbeddingModel(" ")
