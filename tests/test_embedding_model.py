import math
from pathlib import Path

import pytest

import embedding_model as embedding_model_module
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


def test_offline_model_resolution_loads_from_local_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    snapshot = tmp_path / "cached-snapshot"
    snapshot.mkdir()
    calls: list[dict[str, object]] = []

    class LocalModel:
        tokenizer = type("Tokenizer", (), {"model_max_length": 512})()
        max_seq_length = 512

        def __init__(self, path: str, local_files_only: bool = False) -> None:
            calls.append(
                {"path": path, "local_files_only": local_files_only}
            )

        @staticmethod
        def get_sentence_embedding_dimension() -> int:
            return 384

    def local_snapshot(**kwargs: object) -> str:
        calls.append(dict(kwargs))
        return str(snapshot)

    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setattr(
        embedding_model_module,
        "snapshot_download",
        local_snapshot,
    )
    monkeypatch.setattr(
        embedding_model_module,
        "SentenceTransformer",
        LocalModel,
    )

    model = EmbeddingModel(Config.DEFAULT_MODEL)

    assert model.get_snapshot_path() == snapshot.resolve()
    assert calls == [
        {
            "repo_id": Config.DEFAULT_MODEL,
            "local_files_only": True,
        },
        {
            "path": str(snapshot),
            "local_files_only": True,
        },
    ]


def test_offline_model_rejects_missing_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def missing_snapshot(**kwargs: object) -> str:
        raise FileNotFoundError("missing")

    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setattr(
        embedding_model_module,
        "snapshot_download",
        missing_snapshot,
    )

    with pytest.raises(
        RuntimeError,
        match="local snapshot is absent, incomplete, or could not be loaded",
    ):
        EmbeddingModel(Config.DEFAULT_MODEL)


def test_online_incomplete_cache_is_downloaded_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cached = tmp_path / "incomplete"
    repaired = tmp_path / "repaired"
    cached.mkdir()
    repaired.mkdir()
    downloads: list[dict[str, object]] = []
    loaded: list[str] = []

    class RepairableModel:
        tokenizer = type("Tokenizer", (), {"model_max_length": 512})()
        max_seq_length = 512

        def __init__(self, path: str, local_files_only: bool = False) -> None:
            loaded.append(path)
            if path == str(cached):
                raise RuntimeError("incomplete")

        @staticmethod
        def get_sentence_embedding_dimension() -> int:
            return 384

    def snapshot(**kwargs: object) -> str:
        downloads.append(dict(kwargs))
        if kwargs.get("local_files_only"):
            return str(cached)
        return str(repaired)

    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)
    monkeypatch.setattr(embedding_model_module, "snapshot_download", snapshot)
    monkeypatch.setattr(
        embedding_model_module,
        "SentenceTransformer",
        RepairableModel,
    )

    model = EmbeddingModel(Config.DEFAULT_MODEL)

    assert model.get_snapshot_path() == repaired.resolve()
    assert downloads == [
        {
            "repo_id": Config.DEFAULT_MODEL,
            "local_files_only": True,
        },
        {
            "repo_id": Config.DEFAULT_MODEL,
            "force_download": True,
        },
    ]
    assert loaded == [str(cached), str(repaired)]
