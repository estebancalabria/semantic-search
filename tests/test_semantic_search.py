import hashlib
import math
import os
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

import pytest

import semantic_search
from catalog.tracked_files import FileCatalog
from config import Config
from index_synchronizer import IndexSynchronizer
from models.chunk_model import ChunkModel
from models.file_model import FileModel
from semantic_search import SearchFragment, SearchResult, SemanticSearch
from vector_store import VectorStore


DEFAULT_TIMESTAMP = "2026-01-01T00:00:00+00:00"


class DeterministicEmbeddingModel:
    calls: list[tuple[str, str]] = []
    error: Exception | None = None

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def encode(self, text: str, input_type: str = "query") -> list[float]:
        type(self).calls.append((text, input_type))
        if type(self).error is not None:
            raise type(self).error
        return [1.0, 0.0] if text == "consulta exacta" else [0.0, 1.0]


class DeterministicFileSystem:
    journal: object | None = None
    blocked = False

    def __init__(self, config: Config) -> None:
        self.config = config

    @staticmethod
    def normalize_path(path: str | os.PathLike[str]) -> Path:
        return Path(path).expanduser().resolve()

    @contextmanager
    def model_write_lock(self, model: str) -> Iterator[None]:
        if type(self).blocked:
            raise RuntimeError(f"Synchronization for model '{model}' is already running")
        yield

    def read_sync_journal(self, model: str) -> object | None:
        return type(self).journal


class DeterministicCatalog:
    files: list[FileModel] = []
    close_calls = 0

    def __init__(self, model: str, config: Config) -> None:
        self.model = model
        self.config = config

    def list_all(self) -> list[FileModel]:
        return list(type(self).files)

    def close(self) -> None:
        type(self).close_calls += 1


class DeterministicVectorStore:
    results: list[tuple[ChunkModel, float]] = []
    calls: list[tuple[list[float], int, dict[str, object]]] = []
    error: Exception | None = None

    def __init__(self, model: str, config: Config) -> None:
        self.model = model
        self.config = config

    def search(
        self,
        embedding: Sequence[float],
        top: int,
        filters: dict[str, object],
    ) -> list[tuple[ChunkModel, float]]:
        type(self).calls.append((list(embedding), top, dict(filters)))
        if type(self).error is not None:
            raise type(self).error
        allowed = set(filters.get("file_paths", []))
        return [
            result
            for result in type(self).results
            if not allowed or result[0].file_path in allowed
        ]

    @staticmethod
    def retrieval_diagnostics(
        filters: dict[str, object],
        returned_ids: Sequence[str],
    ) -> dict[str, object]:
        expected = {
            chunk.id for chunk, _ in DeterministicVectorStore.results
        }
        returned = set(returned_ids)
        return {
            "filtered_chunk_count": len(expected),
            "unique_returned_count": len(returned),
            "duplicate_returned_count": len(returned_ids) - len(returned),
            "missing_count": len(expected - returned),
            "missing_ids": sorted(expected - returned),
            "stored_by_file": {},
        }


@pytest.fixture
def deterministic_search(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> tuple[SemanticSearch, Config, Path]:
    DeterministicEmbeddingModel.calls = []
    DeterministicEmbeddingModel.error = None
    DeterministicFileSystem.journal = None
    DeterministicFileSystem.blocked = False
    DeterministicCatalog.files = []
    DeterministicCatalog.close_calls = 0
    DeterministicVectorStore.results = []
    DeterministicVectorStore.calls = []
    DeterministicVectorStore.error = None
    monkeypatch.setattr(
        semantic_search, "EmbeddingModel", DeterministicEmbeddingModel
    )
    monkeypatch.setattr(semantic_search, "FileSystem", DeterministicFileSystem)
    monkeypatch.setattr(semantic_search, "FileCatalog", DeterministicCatalog)
    monkeypatch.setattr(
        semantic_search, "VectorStore", DeterministicVectorStore
    )
    config = Config(storage_path=tmp_path / "storage")
    root = tmp_path / "documents"
    return SemanticSearch("test-model", config), config, root


def _file(
    path: Path,
    chunk_count: int = 1,
    *,
    status: str = "ok",
) -> FileModel:
    normalized = path.resolve()
    return FileModel(
        path=str(normalized),
        dir=str(normalized.parent),
        ext=normalized.suffix.lower(),
        size=10,
        mtime=1.0,
        hash="0" * 64 if status == "ok" else None,
        chunk_count=chunk_count if status == "ok" else 0,
        status=status,
        reason=None if status == "ok" else "unexpected",
        detail=None if status == "ok" else "Simulated error",
        indexed_at=DEFAULT_TIMESTAMP,
    )


def _chunk(
    path: Path,
    text: str,
    chunk_index: int = 0,
    *,
    page: int | None = None,
    slide: int | None = None,
    section: str | None = None,
) -> ChunkModel:
    normalized = path.resolve()
    return ChunkModel(
        id=hashlib.sha256(f"{normalized}:{chunk_index}".encode()).hexdigest(),
        file_path=str(normalized),
        text=text,
        chunk_index=chunk_index,
        page=page,
        slide=slide,
        section=section,
    )


def _set_index(chunks: list[tuple[Path, ChunkModel, float]]) -> None:
    counts: dict[Path, int] = {}
    for path, _, _ in chunks:
        counts[path] = counts.get(path, 0) + 1
    DeterministicCatalog.files = [_file(path, counts[path]) for path in counts]
    DeterministicVectorStore.results = [
        (chunk, score) for _, chunk, score in chunks
    ]


def _search(
    search: SemanticSearch,
    root: Path,
    **kwargs: object,
) -> list[SearchResult]:
    options = {
        "prompt": "consulta exacta",
        "path": root,
        "recursive": False,
        "max_depth": None,
        "extensions": None,
        "min_score": 0.0,
        "top": 5,
    }
    options.update(kwargs)
    return search.search(**options)


def test_sea_plan_001_valid_query(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "valido.txt"
    _set_index(
        [(path, _chunk(path, "La autenticación multifactor protege las cuentas."), 0.91)]
    )

    results = _search(search, root)

    assert isinstance(results[0], SearchResult)
    assert isinstance(results[0].fragments[0], SearchFragment)
    assert results[0].score == 0.91
    assert DeterministicEmbeddingModel.calls == [("consulta exacta", "query")]
    assert DeterministicVectorStore.calls[0][1] == 1


def test_sea_plan_002_empty_query(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "documento.txt"
    _set_index([(path, _chunk(path, "Contenido presente."), 0.5)])

    with pytest.raises(ValueError, match="prompt"):
        _search(search, root, prompt="   ")

    assert DeterministicEmbeddingModel.calls == []
    assert DeterministicVectorStore.calls == []


def test_sea_plan_003_empty_index(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search

    assert _search(search, root) == []
    assert DeterministicEmbeddingModel.calls == []


def test_sea_plan_004_multiple_chunks_and_min_score(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "multiples.txt"
    _set_index(
        [
            (path, _chunk(path, "Primer fragmento.", 0), 0.42),
            (path, _chunk(path, "Segundo fragmento.", 1), 0.81),
        ]
    )

    results = _search(search, root, min_score=0.5)

    assert results[0].score == 0.81
    assert [fragment.score for fragment in results[0].fragments] == [0.81]


def test_sea_plan_005_document_tie_breaking(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    values = [
        (root / "c.txt", "Contenido C.", 0.88),
        (root / "a.txt", "Contenido A.", 0.95),
        (root / "b.txt", "Contenido B.", 0.88),
    ]
    _set_index(
        [(path, _chunk(path, text), score) for path, text, score in values]
    )

    results = _search(search, root)

    assert [Path(result.path).name for result in results] == [
        "a.txt",
        "b.txt",
        "c.txt",
    ]


def test_sea_plan_006_exact_retrieval_preserves_other_documents(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    dominant = root / "dominante.txt"
    alternative = root / "alternativo.txt"
    _set_index(
        [
            (dominant, _chunk(dominant, "Coincidencia principal.", 0), 0.98),
            (dominant, _chunk(dominant, "Coincidencia secundaria.", 1), 0.96),
            (alternative, _chunk(alternative, "Documento alternativo."), 0.90),
        ]
    )

    results = _search(search, root, top=2)

    assert DeterministicVectorStore.calls[0][1] == 3
    assert [Path(result.path).name for result in results] == [
        "dominante.txt",
        "alternativo.txt",
    ]

    DeterministicVectorStore.results.pop()
    with pytest.raises(
        RuntimeError,
        match="incomplete search result.*Diagnostics.*filtered=2.*missing=0",
    ):
        _search(search, root, top=2)


def test_sea_plan_007_fragment_and_document_order(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "manual.pdf"
    _set_index(
        [
            (path, _chunk(path, "Fragmento de la página tres.", 2, page=3), 0.84),
            (path, _chunk(path, "Fragmento de la página dos.", 1, page=2), 0.92),
            (path, _chunk(path, "Fragmento de la página uno.", 0, page=1), 0.92),
        ]
    )

    result = _search(search, root, top=1)[0]

    assert result.score == 0.92
    assert [fragment.chunk_index for fragment in result.fragments] == [0, 1, 2]
    assert [fragment.page for fragment in result.fragments] == [1, 2, 3]


def test_sea_plan_008_min_score_is_inclusive(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    indexed = []
    for name, text, score in [
        ("alto.txt", "Alto.", 0.90),
        ("limite.txt", "Límite.", 0.60),
        ("bajo.txt", "Bajo.", 0.59),
    ]:
        path = root / name
        indexed.append((path, _chunk(path, text), score))
    _set_index(indexed)

    results = _search(search, root, min_score=0.60)

    assert {Path(result.path).name for result in results} == {
        "alto.txt",
        "limite.txt",
    }


def test_sea_plan_009_top_counts_documents(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    a = root / "a.txt"
    b = root / "b.txt"
    c = root / "c.txt"
    _set_index(
        [
            (a, _chunk(a, "A0", 0), 0.95),
            (a, _chunk(a, "A1", 1), 0.94),
            (b, _chunk(b, "B"), 0.80),
            (c, _chunk(c, "C"), 0.75),
        ]
    )

    results = _search(search, root, top=2)

    assert [Path(result.path).name for result in results] == ["a.txt", "b.txt"]
    assert len(results[0].fragments) == 2


def test_sea_plan_010_path_and_depth_filters(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    paths = [
        root / "raiz.txt",
        root / "sub" / "hijo.txt",
        root / "sub" / "nivel2" / "nieto.txt",
        root.parent / "root-viejo" / "fuera.txt",
    ]
    _set_index([(path, _chunk(path, path.name), 0.5) for path in paths])

    assert sorted(Path(result.path).name for result in _search(search, root)) == [
        "raiz.txt"
    ]
    assert sorted(
        Path(result.path).name
        for result in _search(search, root, max_depth=1)
    ) == ["hijo.txt", "raiz.txt"]
    assert sorted(
        Path(result.path).name
        for result in _search(search, root, recursive=True)
    ) == ["hijo.txt", "nieto.txt", "raiz.txt"]


def test_sea_plan_011_format_filters(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    paths = [root / "notas.txt", root / "guia.md", root / "documento.pdf"]
    _set_index([(path, _chunk(path, path.name), 0.5) for path in paths])

    results = _search(search, root, extensions="TXT, md")

    assert {Path(result.path).suffix for result in results} == {".txt", ".md"}
    with pytest.raises(ValueError, match="Unsupported"):
        _search(search, root, extensions=["csv"])


def test_sea_plan_012_combined_filters(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    paths = [
        root / "a.txt",
        root / "sub" / "b.md",
        root / "sub" / "c.txt",
        root.parent / "otro" / "d.txt",
    ]
    _set_index([(path, _chunk(path, path.name), 0.5) for path in paths])

    results = _search(search, root, max_depth=1, extensions=["txt"])

    assert {Path(result.path).name for result in results} == {"a.txt", "c.txt"}
    filters = DeterministicVectorStore.calls[-1][2]
    assert set(filters["file_paths"]) == {
        str((root / "a.txt").resolve()),
        str((root / "sub" / "c.txt").resolve()),
    }
    assert filters["format"] == "txt"


def test_sea_plan_013_no_matches(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "irrelevante.txt"
    _set_index([(path, _chunk(path, "Irrelevante."), 0.2)])

    assert _search(search, root, min_score=0.8) == []


def test_sea_plan_014_deleted_document_uses_catalog_only(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    persisted = root / "persistente.txt"
    deleted = root / "eliminado.txt"
    DeterministicCatalog.files = [_file(persisted), _file(deleted)]
    DeterministicVectorStore.results = [
        (_chunk(persisted, "Permanece."), 0.9),
        (_chunk(deleted, "Fue eliminado."), 0.8),
    ]

    assert len(_search(search, root)) == 2

    DeterministicCatalog.files = [_file(persisted)]
    DeterministicVectorStore.results = [
        (_chunk(persisted, "Permanece."), 0.9)
    ]
    assert [Path(result.path).name for result in _search(search, root)] == [
        "persistente.txt"
    ]


def test_sea_plan_015_modified_document_uses_index_version(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "modificado.txt"
    _set_index(
        [(path, _chunk(path, "Versión nueva sobre redes informáticas."), 0.9)]
    )

    result = _search(search, root, prompt="consulta secundaria")[0]

    assert result.fragments[0].text == "Versión nueva sobre redes informáticas."
    assert "anterior" not in result.fragments[0].text


def test_sea_plan_016_persistence_between_instances(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class QueryModel:
        def __init__(self, model_name: str) -> None:
            pass

        def encode(self, text: str, input_type: str = "query") -> list[float]:
            return [1.0, 0.0, 0.0]

    monkeypatch.setattr(semantic_search, "EmbeddingModel", QueryModel)
    config = Config(storage_path=tmp_path / "storage")
    path = tmp_path / "documents" / "persistente.txt"
    chunk = ChunkModel(
        id="persistente-0",
        file_path=str(path.resolve()),
        text="Las bases de datos vectoriales recuperan documentos.",
        chunk_index=0,
        page=None,
        slide=None,
        embedding=[1.0, 0.0, 0.0],
    )
    VectorStore("test-model", config).add_chunks([chunk])
    catalog = FileCatalog("test-model", config)
    catalog.save_indexed(_file(path))
    catalog.close()

    first = SemanticSearch("test-model", config).search(
        "consulta", path.parent, min_score=0.0, top=5
    )
    second = SemanticSearch("test-model", config).search(
        "consulta", path.parent, min_score=0.0, top=5
    )

    assert first == second
    assert first[0].fragments[0].text == chunk.text


def test_sea_plan_017_active_synchronization_is_rejected(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    DeterministicFileSystem.blocked = True

    with pytest.raises(RuntimeError, match="already running"):
        _search(search, root)

    assert DeterministicEmbeddingModel.calls == []
    assert DeterministicVectorStore.calls == []


def test_sea_plan_018_pending_journal_is_rejected(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    DeterministicFileSystem.journal = {
        "kind": "reindex",
        "model": "test-model",
    }

    with pytest.raises(RuntimeError, match="pending synchronization journal"):
        _search(search, root)

    assert DeterministicEmbeddingModel.calls == []
    assert DeterministicVectorStore.calls == []


def test_sea_plan_019_embedding_error_is_propagated(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "valido.txt"
    _set_index([(path, _chunk(path, "Contenido indexado."), 0.9)])
    DeterministicEmbeddingModel.error = RuntimeError("simulated embedding failure")

    with pytest.raises(RuntimeError, match="simulated embedding failure"):
        _search(search, root)

    assert DeterministicVectorStore.calls == []
    assert DeterministicCatalog.close_calls == 1


def test_sea_plan_020_vector_store_error_is_propagated(
    deterministic_search: tuple[SemanticSearch, Config, Path],
) -> None:
    search, _, root = deterministic_search
    path = root / "valido.txt"
    _set_index([(path, _chunk(path, "Contenido indexado."), 0.9)])
    DeterministicVectorStore.error = RuntimeError("simulated storage failure")

    with pytest.raises(RuntimeError, match="simulated storage failure"):
        _search(search, root)

    assert DeterministicCatalog.close_calls == 1


def test_sea_plan_021_semantic_search_with_default_model(
    tmp_path: Path,
) -> None:
    root = tmp_path / "semantic_test"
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
    root.mkdir()
    for name, text in documents.items():
        (root / name).write_text(text, encoding="utf-8")
    config = Config(storage_path=tmp_path / "storage")
    synchronizer = IndexSynchronizer(
        Config.DEFAULT_MODEL,
        config.get_chunk_size(),
        config.get_chunk_overlap(),
        config,
    )
    synchronizer.synchronize(root)
    search = SemanticSearch(Config.DEFAULT_MODEL, config)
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

    for prompt, expected in expectations:
        results = search.search(
            prompt,
            root,
            min_score=0.0,
            top=3,
        )
        assert Path(results[0].path).name == expected
        assert len({result.path for result in results}) == len(results)
        assert [result.score for result in results] == sorted(
            (result.score for result in results),
            reverse=True,
        )
        assert all(result.fragments for result in results)
        assert all(
            math.isfinite(result.score) and 0.0 <= result.score <= 1.0
            for result in results
        )
