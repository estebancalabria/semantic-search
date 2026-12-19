import math
from pathlib import Path

import pytest

from config import Config
from embedding_model import EmbeddingModel
from models.chunk_model import ChunkModel
from vector_store import VectorStore


@pytest.fixture(scope="module")
def embedding_model() -> EmbeddingModel:
    return EmbeddingModel(Config.DEFAULT_MODEL)


def _chunk(
    embedding_model: EmbeddingModel,
    file_path: Path,
    text: str,
    index: int = 0,
) -> ChunkModel:
    return ChunkModel(
        id=f"{file_path.name}-{index}",
        file_path=str(file_path.resolve()),
        text=text,
        chunk_index=index,
        page=None,
        slide=None,
        embedding=embedding_model.encode(text, input_type="passage"),
    )


def test_persists_embeddings_between_store_instances(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    config = Config(storage_path=tmp_path / "storage")
    path = tmp_path / "documento.txt"
    chunk = _chunk(
        embedding_model,
        path,
        "Las bases de datos vectoriales recuperan documentos mediante similitud semántica.",
    )

    VectorStore(Config.DEFAULT_MODEL, config).add_chunks([chunk])
    reopened = VectorStore(Config.DEFAULT_MODEL, config)

    assert reopened.count_by_file(str(path.resolve())) == 1
    results = reopened.search(
        embedding_model.encode("búsqueda por similitud semántica"),
        1,
        {},
    )
    assert results[0][0].text == chunk.text
    assert 0 <= results[0][1] <= 1


def test_deletes_and_counts_exact_file_only(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    first = tmp_path / "a.txt"
    prefix_match = tmp_path / "ab.txt"
    store.add_chunks(
        [
            _chunk(embedding_model, first, "primero", 0),
            _chunk(embedding_model, first, "segundo", 1),
            _chunk(embedding_model, prefix_match, "tercero", 0),
        ]
    )

    assert store.count_by_file(str(first.resolve())) == 2
    store.delete_by_file(str(first.resolve()))

    assert store.count_by_file(str(first.resolve())) == 0
    assert store.count_by_file(str(prefix_match.resolve())) == 1


def test_upsert_is_idempotent(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    path = tmp_path / "documento.txt"
    chunk = _chunk(embedding_model, path, "contenido")

    store.add_chunks([chunk])
    store.add_chunks([chunk])

    assert store.count_by_file(str(path.resolve())) == 1


def test_rejects_chunks_without_embeddings(
    tmp_path: Path,
) -> None:
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    chunk = ChunkModel(
        id="missing-embedding",
        file_path=str((tmp_path / "documento.txt").resolve()),
        text="contenido",
        chunk_index=0,
        page=None,
        slide=None,
    )

    with pytest.raises(ValueError, match="embedding"):
        store.add_chunks([chunk])


def test_filters_by_exact_path_and_format(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    text_path = tmp_path / "notas.txt"
    pdf_path = tmp_path / "documento.pdf"
    markdown_path = tmp_path / "guia.md"
    store.add_chunks(
        [
            _chunk(embedding_model, text_path, "notas textuales"),
            _chunk(embedding_model, pdf_path, "documento técnico"),
            _chunk(embedding_model, markdown_path, "guía de instalación"),
        ]
    )
    query = embedding_model.encode("documentación", input_type="query")

    by_format = store.search(query, 10, {"format": "txt"})
    by_path = store.search(
        query,
        10,
        {"file_path": str(pdf_path.resolve()), "format": ".pdf"},
    )

    assert [chunk.file_path for chunk, _ in by_format] == [
        str(text_path.resolve())
    ]
    assert [chunk.file_path for chunk, _ in by_path] == [
        str(pdf_path.resolve())
    ]
    with pytest.raises(ValueError, match="filter"):
        store.search(query, 1, {"unknown": "value"})
    with pytest.raises(ValueError, match="format"):
        store.search(query, 1, {"format": "csv"})


def test_filters_by_multiple_file_paths_inside_chromadb(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    first = tmp_path / "a.txt"
    second = tmp_path / "b.txt"
    excluded = tmp_path / "c.txt"
    store.add_chunks(
        [
            _chunk(embedding_model, first, "primero"),
            _chunk(embedding_model, second, "segundo"),
            _chunk(embedding_model, excluded, "tercero"),
        ]
    )

    results = store.search(
        embedding_model.encode("contenido", input_type="query"),
        3,
        {
            "file_paths": [str(first.resolve()), str(second.resolve())],
            "format": "txt",
        },
    )

    assert {chunk.file_path for chunk, _ in results} == {
        str(first.resolve()),
        str(second.resolve()),
    }


def test_scores_are_sorted_finite_and_bounded(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    store.add_chunks(
        [
            _chunk(
                embedding_model,
                tmp_path / "ia.txt",
                "El aprendizaje automático permite identificar patrones en conjuntos de datos.",
            ),
            _chunk(
                embedding_model,
                tmp_path / "seguridad.txt",
                "La autenticación multifactor agrega protección a las cuentas.",
            ),
            _chunk(
                embedding_model,
                tmp_path / "redes.txt",
                "Los routers conectan redes informáticas diferentes.",
            ),
        ]
    )

    results = store.search(
        embedding_model.encode("protección de cuentas", input_type="query"),
        3,
        {},
    )
    scores = [score for _, score in results]

    assert len(scores) == 3
    assert scores == sorted(scores, reverse=True)
    assert all(math.isfinite(score) and 0 <= score <= 1 for score in scores)
    with pytest.raises(ValueError, match="top"):
        store.search([0.0] * 384, 0, {})
    with pytest.raises(ValueError, match="finite"):
        store.search([float("nan")] * 384, 1, {})


def test_clear_only_rebuilds_current_model_collection(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    config = Config(storage_path=tmp_path / "storage")
    first = VectorStore(Config.DEFAULT_MODEL, config)
    second = VectorStore("other-model", config)
    first_chunk = _chunk(
        embedding_model, tmp_path / "first.txt", "primera colección"
    )
    second_chunk = _chunk(
        embedding_model, tmp_path / "second.txt", "segunda colección"
    )
    first.add_chunks([first_chunk])
    second.add_chunks([second_chunk])

    first.clear()

    assert first.count_by_file(first_chunk.file_path) == 0
    assert second.count_by_file(second_chunk.file_path) == 1
    first.add_chunks([first_chunk])
    assert first.count_by_file(first_chunk.file_path) == 1


def test_retrieval_diagnostics_identify_missing_ids(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    chunks = [
        _chunk(embedding_model, first, "primero", 0),
        _chunk(embedding_model, second, "segundo", 0),
    ]
    store.add_chunks(chunks)

    diagnostics = store.retrieval_diagnostics(
        {"file_paths": [str(first.resolve()), str(second.resolve())]},
        [chunks[0].id],
    )

    assert diagnostics["filtered_chunk_count"] == 2
    assert diagnostics["unique_returned_count"] == 1
    assert diagnostics["missing_count"] == 1
    assert diagnostics["missing_ids"] == [chunks[1].id]
    assert diagnostics["stored_by_file"] == {
        str(first.resolve()): 1,
        str(second.resolve()): 1,
    }


def test_semantic_search_sea_001(
    embedding_model: EmbeddingModel,
    tmp_path: Path,
) -> None:
    documents = {
        "ia.txt": (
            "El aprendizaje automático permite identificar patrones en conjuntos "
            "de datos. Los algoritmos analizan ejemplos para construir modelos "
            "capaces de realizar predicciones."
        ),
        "seguridad.txt": (
            "La autenticación multifactor agrega una capa adicional de protección "
            "a las cuentas. Para ingresar, el usuario debe proporcionar más de "
            "una forma de verificación de identidad."
        ),
        "redes.txt": (
            "Los routers permiten conectar redes informáticas diferentes. Estos "
            "dispositivos encaminan paquetes de datos entre redes utilizando "
            "información de direccionamiento."
        ),
    }
    store = VectorStore(
        Config.DEFAULT_MODEL,
        Config(storage_path=tmp_path / "storage"),
    )
    store.add_chunks(
        [
            _chunk(embedding_model, tmp_path / filename, text)
            for filename, text in documents.items()
        ]
    )
    expectations = [
        (
            "¿Cómo se puede impedir que una persona ingrese a una cuenta sin "
            "demostrar su identidad?",
            "seguridad.txt",
        ),
        (
            "¿Cómo aprenden los sistemas informáticos a realizar predicciones "
            "utilizando ejemplos?",
            "ia.txt",
        ),
        (
            "¿Qué dispositivos permiten enviar información entre distintas redes "
            "de computadoras?",
            "redes.txt",
        ),
    ]

    for query, expected in expectations:
        results = store.search(
            embedding_model.encode(query, input_type="query"), 3, {}
        )
        assert Path(results[0][0].file_path).name == expected
