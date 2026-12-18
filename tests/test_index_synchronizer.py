import hashlib
import logging
import os
from pathlib import Path

import pytest

import index_synchronizer
from catalog.tracked_files import FileCatalog
from config import Config
from file_system import FileScanResult, FileSystem, FileSystemError
from index_synchronizer import IndexSynchronizer, PROGRESS_LOGGER_NAME
from vector_store import VectorStore


class DeterministicEmbeddingModel:
    batch_calls: list[list[str]] = []

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def count_tokens(self, text: str, input_type: str = "passage") -> int:
        return len(text)

    def get_max_tokens(self) -> int:
        return 100_000

    def encode_batch(
        self,
        texts: list[str],
        input_type: str = "passage",
    ) -> list[list[float]]:
        type(self).batch_calls.append(list(texts))
        return [_vector(text) for text in texts]


@pytest.fixture
def fake_embeddings(monkeypatch: pytest.MonkeyPatch) -> type[DeterministicEmbeddingModel]:
    DeterministicEmbeddingModel.batch_calls = []
    monkeypatch.setattr(
        index_synchronizer,
        "EmbeddingModel",
        DeterministicEmbeddingModel,
    )
    return DeterministicEmbeddingModel


def _vector(text: str) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return [
        digest[0] / 255,
        digest[1] / 255,
        digest[2] / 255,
    ]


def _write(path: Path, content: str | bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    return path


def _synchronizer(
    tmp_path: Path,
    *,
    model: str = "test-model",
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> tuple[IndexSynchronizer, Config]:
    config = Config(
        storage_path=tmp_path / "storage",
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return (
        IndexSynchronizer(model, chunk_size, chunk_overlap, config),
        config,
    )


def _catalog(model: str, config: Config) -> FileCatalog:
    return FileCatalog(model, config)


def _chunks_for(
    model: str,
    config: Config,
    path: Path,
) -> list[str]:
    results = VectorStore(model, config).search(
        [0.0, 0.0, 0.0],
        10_000,
        {"file_path": str(path.resolve())},
    )
    return [chunk.text for chunk, _ in sorted(
        results, key=lambda item: item[0].chunk_index
    )]


def _version(version: str) -> str:
    return "".join(
        f"{version}-{index:02d}-" + ("x" * 58)
        for index in range(40)
    )


def _prepare_partial_failure(
    synchronizer: IndexSynchronizer,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, str, str]:
    old = _version("V1")
    new = _version("V2")
    path = _write(root / "interrupcion.txt", old)
    synchronizer.synchronize(root)
    assert (
        synchronizer._vector_store.count_by_file(str(path.resolve())) == 40
    )
    store = synchronizer._vector_store
    original_add = store.add_chunks
    calls = 0

    def fail_second_batch(chunks: object) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("simulated partial write")
        original_add(chunks)

    path.write_text(new, encoding="utf-8")
    monkeypatch.setattr(store, "add_chunks", fail_second_batch)
    with pytest.raises(RuntimeError, match="partial write"):
        synchronizer.synchronize(root)
    monkeypatch.setattr(store, "add_chunks", original_add)
    return path, old, new


def test_syn_001_first_indexing(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "sync"
    files = {
        "ia.txt": "El aprendizaje automático permite identificar patrones en conjuntos de datos.",
        "seguridad.txt": "La autenticación multifactor protege las cuentas contra accesos no autorizados.",
        "redes.txt": "Los routers permiten comunicar dispositivos entre diferentes redes.",
    }
    for name, text in files.items():
        _write(root / name, text)
    synchronizer, config = _synchronizer(tmp_path)

    counters = synchronizer.synchronize(root)

    catalog = _catalog("test-model", config)
    indexed = catalog.list_all()
    assert counters == {
        "files_scanned": 3,
        "files_indexed": 3,
        "files_deleted": 0,
        "files_failed": 0,
    }
    assert len(indexed) == 3
    assert all(file.status == "ok" and file.chunk_count > 0 for file in indexed)
    assert all(
        VectorStore("test-model", config).count_by_file(file.path)
        == file.chunk_count
        for file in indexed
    )
    assert len(fake_embeddings.batch_calls) == 3
    assert not any(path.name in {"catalog.sqlite3", "chroma"} for path in root.iterdir())
    catalog.close()


def test_syn_002_second_run_without_changes(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "sync"
    for name, text in {
        "ia.txt": "Inteligencia artificial.",
        "seguridad.txt": "Seguridad.",
        "redes.txt": "Redes.",
    }.items():
        _write(root / name, text)
    synchronizer, _ = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    calls = len(fake_embeddings.batch_calls)

    counters = synchronizer.synchronize(root)

    assert counters["files_indexed"] == 0
    assert len(fake_embeddings.batch_calls) == calls


def test_syn_003_adds_document(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "sync"
    _write(root / "ia.txt", "Contenido inicial.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    _write(
        root / "bases.txt",
        "Las bases de datos vectoriales comparan embeddings para recuperar información.",
    )
    before_calls = len(fake_embeddings.batch_calls)

    counters = synchronizer.synchronize(root)

    assert counters["files_indexed"] == 1
    assert len(fake_embeddings.batch_calls) == before_calls + 1
    catalog = _catalog("test-model", config)
    assert len(catalog.list_all()) == 2
    catalog.close()


def test_syn_004_replaces_modified_content(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "sync"
    path = _write(root / "ia.txt", "La inteligencia artificial identifica patrones en datos.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    catalog = _catalog("test-model", config)
    previous_hash = catalog.find_by_path(str(path.resolve())).hash
    catalog.close()
    path.write_text(
        "Los sistemas de inteligencia artificial generativa producen texto a partir de instrucciones.",
        encoding="utf-8",
    )

    counters = synchronizer.synchronize(root)

    catalog = _catalog("test-model", config)
    file = catalog.find_by_path(str(path.resolve()))
    assert counters["files_indexed"] == 1
    assert file is not None and file.hash != previous_hash
    assert any("generativa" in chunk for chunk in _chunks_for("test-model", config, path))
    assert not any("identifica patrones" in chunk for chunk in _chunks_for("test-model", config, path))
    catalog.close()


def test_syn_005_mtime_change_without_hash_change(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "sync"
    path = _write(root / "nota.txt", "Contenido semántico estable.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    catalog = _catalog("test-model", config)
    before = catalog.find_by_path(str(path.resolve()))
    catalog.close()
    calls = len(fake_embeddings.batch_calls)
    os.utime(path, (before.mtime + 60, before.mtime + 60))

    counters = synchronizer.synchronize(root)

    catalog = _catalog("test-model", config)
    after = catalog.find_by_path(str(path.resolve()))
    assert counters["files_indexed"] == 0
    assert after.hash == before.hash
    assert after.mtime == before.mtime + 60
    assert len(fake_embeddings.batch_calls) == calls
    catalog.close()


def test_syn_006_deletes_document(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "sync"
    removed = _write(root / "uno.txt", "Primero.")
    kept = _write(root / "dos.txt", "Segundo.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    removed.unlink()

    counters = synchronizer.synchronize(root)

    catalog = _catalog("test-model", config)
    assert counters["files_deleted"] == 1
    assert catalog.find_by_path(str(removed.resolve())) is None
    assert catalog.find_by_path(str(kept.resolve())) is not None
    assert VectorStore("test-model", config).count_by_file(str(removed.resolve())) == 0
    catalog.close()


def test_syn_007_handles_rename(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "sync"
    old = _write(root / "antes.txt", "Este contenido cambia de nombre pero no de bytes.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    new = old.rename(root / "despues.txt")

    counters = synchronizer.synchronize(root)

    catalog = _catalog("test-model", config)
    assert counters["files_indexed"] == 1
    assert counters["files_deleted"] == 1
    assert catalog.find_by_path(str(old.resolve())) is None
    assert catalog.find_by_path(str(new.resolve())) is not None
    catalog.close()


def test_syn_008_preserves_directories_a_and_b(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    first = tmp_path / "A"
    second = tmp_path / "B"
    path_a = _write(first / "a.txt", "Documento de la carpeta A.")
    path_b = _write(second / "b.txt", "Documento de la carpeta B.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(first)
    synchronizer.synchronize(second)
    calls = len(fake_embeddings.batch_calls)

    counters = synchronizer.synchronize(first)

    catalog = _catalog("test-model", config)
    assert counters["files_indexed"] == 0
    assert len(catalog.list_all()) == 2
    assert len(fake_embeddings.batch_calls) == calls
    store = VectorStore("test-model", config)
    assert store.count_by_file(str(path_a.resolve())) > 0
    assert store.count_by_file(str(path_b.resolve())) > 0
    assert not (first / "catalog.sqlite3").exists()
    assert not (second / "catalog.sqlite3").exists()
    catalog.close()


def test_syn_009_overlapping_scans_do_not_duplicate(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "root"
    _write(root / "raiz.txt", "Raíz.")
    _write(root / "sub" / "hijo.txt", "Hijo.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root, recursive=True)

    counters = synchronizer.synchronize(root / "sub", recursive=True)

    catalog = _catalog("test-model", config)
    assert counters["files_indexed"] == 0
    assert len(catalog.list_all()) == 2
    catalog.close()


def test_syn_010_filters_extension_and_depth(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "scope"
    _write(root / "raiz.txt", "Raíz TXT.")
    _write(root / "raiz.md", "Raíz MD.")
    _write(root / "nivel1" / "uno.txt", "Uno TXT.")
    deep = _write(root / "nivel1" / "dos" / "nivel2.txt", "Dos TXT.")
    synchronizer, config = _synchronizer(tmp_path)

    synchronizer.synchronize(root, max_depth=1, extensions=["txt"])
    synchronizer.synchronize(root, recursive=True, extensions=["md"])

    catalog = _catalog("test-model", config)
    paths = {file.path for file in catalog.list_all()}
    assert (root / "raiz.txt").resolve().as_posix() in {
        Path(path).as_posix() for path in paths
    }
    assert str(deep.resolve()) not in paths
    assert len(paths) == 3
    catalog.close()


def test_syn_011_incomplete_scan_preserves_candidates(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "incompleto"
    visible = _write(root / "visto.txt", "Visible.")
    retained = _write(
        root / "bloqueado" / "ausente.txt",
        "No debe eliminarse.",
    )
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root, recursive=True)
    visible.unlink()
    monkeypatch.setattr(
        synchronizer._file_system,
        "list_files",
        lambda *args, **kwargs: FileScanResult(
            files=[],
            errors=[
                FileSystemError(
                    str((root / "bloqueado").resolve()),
                    "PermissionError",
                    "access denied",
                )
            ],
            is_complete=False,
        ),
    )

    counters = synchronizer.synchronize(root, recursive=True)

    catalog = _catalog("test-model", config)
    assert counters["files_deleted"] == 0
    assert catalog.find_by_path(str(retained.resolve())) is not None
    assert catalog.find_by_path(str(visible.resolve())) is not None
    catalog.close()


def test_syn_012_records_empty_corrupt_and_locked_documents(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "errors"
    empty = _write(root / "vacio.txt", "")
    corrupt = _write(root / "corrupto.pdf", b"not-a-pdf")
    locked = _write(
        root / "bloqueado.txt",
        "Este archivo está temporalmente bloqueado.",
    )
    valid = _write(root / "valido.txt", "Documento válido que debe continuar.")
    synchronizer, config = _synchronizer(tmp_path)
    original_info = synchronizer._file_system.get_file_info

    def inaccessible(path: object) -> object:
        if Path(path) == locked.resolve():
            raise PermissionError("access denied")
        return original_info(path)

    monkeypatch.setattr(synchronizer._file_system, "get_file_info", inaccessible)
    counters = synchronizer.synchronize(root)

    catalog = _catalog("test-model", config)
    files = {Path(file.path).name: file for file in catalog.list_all()}
    assert counters["files_failed"] == 2
    assert files["vacio.txt"].status == "skipped"
    assert files["vacio.txt"].reason == "empty"
    assert files["corrupto.pdf"].status == "error"
    assert files["corrupto.pdf"].reason == "corrupt"
    assert files["bloqueado.txt"].status == "error"
    assert files["bloqueado.txt"].reason == "locked"
    assert files["valido.txt"].status == "ok"
    assert all(files[name].chunk_count == 0 for name in [
        "vacio.txt", "corrupto.pdf", "bloqueado.txt"
    ])
    assert all(path.exists() for path in [empty, corrupt, locked, valid])
    catalog.close()


def test_syn_013_reindexes_all_models_documents(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = tmp_path / "A"
    second = tmp_path / "B"
    a = _write(first / "a.txt", "A conservado.")
    b = _write(second / "b.txt", "B conservado.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(first)
    synchronizer.synchronize(second)
    original_clear = synchronizer._vector_store.clear
    calls = 0

    def clear() -> None:
        nonlocal calls
        calls += 1
        original_clear()

    monkeypatch.setattr(synchronizer._vector_store, "clear", clear)
    synchronizer.reindex(first, recursive=True)

    assert calls == 1
    store = VectorStore("test-model", config)
    assert store.count_by_file(str(a.resolve())) > 0
    assert store.count_by_file(str(b.resolve())) > 0


def test_syn_014_reindexes_when_chunking_changes(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "chunking"
    path = _write(root / "configuracion.txt", "ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 116)
    first, config = _synchronizer(tmp_path, chunk_size=1000, chunk_overlap=150)
    first.synchronize(root)
    old_hash = _catalog("test-model", config).find_by_path(str(path.resolve())).hash
    second, _ = _synchronizer(tmp_path, chunk_size=500, chunk_overlap=75)
    original_clear = second._vector_store.clear
    calls = 0

    def clear() -> None:
        nonlocal calls
        calls += 1
        original_clear()

    monkeypatch.setattr(second._vector_store, "clear", clear)
    second.synchronize(root)

    catalog = _catalog("test-model", config)
    file = catalog.find_by_path(str(path.resolve()))
    assert calls == 1
    assert file.hash == old_hash
    assert all(len(text) <= 500 for text in _chunks_for("test-model", config, path))
    catalog.close()


def test_syn_015_interrupts_after_first_32_chunk_batch(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "partial"
    synchronizer, config = _synchronizer(
        tmp_path,
        chunk_size=64,
        chunk_overlap=0,
    )
    path, old, new = _prepare_partial_failure(
        synchronizer, root, monkeypatch
    )
    catalog = _catalog("test-model", config)
    file = catalog.find_by_path(str(path.resolve()))
    chunks = _chunks_for("test-model", config, path)
    assert len(_version("V2")) / 64 == 40
    assert len(chunks) == 32
    assert all(chunk.startswith("V2-") for chunk in chunks)
    assert not any(chunk.startswith("V1-") for chunk in chunks)
    assert file.hash == hashlib.sha256(old.encode()).hexdigest()
    assert file.chunk_count == 40
    assert FileSystem(config).read_sync_journal("test-model") is not None
    assert hashlib.sha256(new.encode()).hexdigest() != file.hash
    catalog.close()


def test_syn_016_recovers_partial_write(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "partial"
    synchronizer, config = _synchronizer(
        tmp_path,
        chunk_size=64,
        chunk_overlap=0,
    )
    path, _, new = _prepare_partial_failure(synchronizer, root, monkeypatch)
    recovered, _ = _synchronizer(
        tmp_path,
        chunk_size=64,
        chunk_overlap=0,
    )

    counters = recovered.synchronize(root)

    catalog = _catalog("test-model", config)
    file = catalog.find_by_path(str(path.resolve()))
    chunks = _chunks_for("test-model", config, path)
    assert file.hash == hashlib.sha256(new.encode()).hexdigest()
    assert file.chunk_count == 40
    assert len(chunks) == 40
    assert all(chunk.startswith("V2-") for chunk in chunks)
    assert not any(chunk.startswith("V1-") for chunk in chunks)
    assert counters["files_indexed"] == 1
    assert FileSystem(config).read_sync_journal("test-model") is None
    assert recovered.synchronize(root)["files_indexed"] == 0
    catalog.close()


def test_syn_017_serializes_same_model_lock(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    _write(tmp_path / "docs" / "concurrencia.txt", "Solo una sincronización puede publicar.")
    first, config = _synchronizer(tmp_path)
    second, _ = _synchronizer(tmp_path)
    with first._file_system.model_write_lock("test-model"):
        with pytest.raises(RuntimeError, match="already running"):
            second.synchronize(tmp_path / "docs")
        with _synchronizer(tmp_path, model="other-model")[0]._file_system.model_write_lock(
            "other-model"
        ):
            pass

    first.synchronize(tmp_path / "docs")
    catalog = _catalog("test-model", config)
    assert len(catalog.list_all()) == 1
    catalog.close()


def test_syn_018_recovers_interrupted_reindex(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = tmp_path / "A"
    second = tmp_path / "B"
    a = _write(first / "a.txt", "A conservado.")
    b = _write(second / "b.txt", "B conservado.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(first)
    synchronizer.synchronize(second)
    original_add = synchronizer._vector_store.add_chunks
    calls = 0

    def fail_second_file(chunks: object) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("interrupted reindex")
        original_add(chunks)

    monkeypatch.setattr(synchronizer._vector_store, "add_chunks", fail_second_file)
    with pytest.raises(RuntimeError, match="interrupted reindex"):
        synchronizer.reindex(first, recursive=True)
    journal = FileSystem(config).read_sync_journal("test-model")
    assert journal["kind"] == "reindex"
    assert journal["current_file"]["path"] == str(b.resolve())
    monkeypatch.setattr(synchronizer._vector_store, "add_chunks", original_add)

    recovered, _ = _synchronizer(tmp_path)
    recovered.synchronize(first)

    store = VectorStore("test-model", config)
    assert store.count_by_file(str(a.resolve())) > 0
    assert store.count_by_file(str(b.resolve())) > 0
    assert FileSystem(config).read_sync_journal("test-model") is None


def test_syn_019_recovers_equal_chunk_counts(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "same-count"
    old = _version("V1")
    new = _version("V2")
    path = _write(root / "mismo_conteo.txt", old)
    synchronizer, config = _synchronizer(
        tmp_path,
        chunk_size=64,
        chunk_overlap=0,
    )
    synchronizer.synchronize(root)
    assert (
        synchronizer._vector_store.count_by_file(str(path.resolve())) == 40
    )
    path.write_text(new, encoding="utf-8")
    original_save = FileCatalog.save_indexed

    def fail_save(catalog: FileCatalog, file: object) -> None:
        if file.path == str(path.resolve()):
            raise RuntimeError("simulated sqlite failure")
        original_save(catalog, file)

    monkeypatch.setattr(FileCatalog, "save_indexed", fail_save)
    with pytest.raises(RuntimeError, match="sqlite failure"):
        synchronizer.synchronize(root)
    catalog = _catalog("test-model", config)
    file = catalog.find_by_path(str(path.resolve()))
    chunks = _chunks_for("test-model", config, path)
    assert len(chunks) == file.chunk_count == 40
    assert file.hash == hashlib.sha256(old.encode()).hexdigest()
    assert all(chunk.startswith("V2-") for chunk in chunks)
    catalog.close()
    monkeypatch.setattr(FileCatalog, "save_indexed", original_save)

    recovered, _ = _synchronizer(
        tmp_path,
        chunk_size=64,
        chunk_overlap=0,
    )
    recovered.synchronize(root)
    catalog = _catalog("test-model", config)
    recovered_file = catalog.find_by_path(str(path.resolve()))
    assert recovered_file.hash == hashlib.sha256(new.encode()).hexdigest()
    assert all(
        chunk.startswith("V2-")
        for chunk in _chunks_for("test-model", config, path)
    )
    assert FileSystem(config).read_sync_journal("test-model") is None
    catalog.close()


def test_syn_020_preserves_inaccessible_file_during_reindex(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = tmp_path / "A"
    second = tmp_path / "B"
    a = _write(first / "disponible.txt", "Contenido accesible de A.")
    b = _write(second / "inaccesible.txt", "Contenido de B que debe conservarse.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(first)
    synchronizer.synchronize(second)
    original_info = synchronizer._file_system.get_file_info
    original_clear = synchronizer._vector_store.clear
    clear_calls = 0

    def inaccessible(path: object) -> object:
        if Path(path) == b.resolve():
            raise PermissionError("temporarily inaccessible")
        return original_info(path)

    def clear() -> None:
        nonlocal clear_calls
        clear_calls += 1
        original_clear()

    monkeypatch.setattr(synchronizer._file_system, "get_file_info", inaccessible)
    monkeypatch.setattr(synchronizer._vector_store, "clear", clear)
    with pytest.raises(PermissionError, match="inaccessible"):
        synchronizer.reindex(first, recursive=True)
    catalog = _catalog("test-model", config)
    assert clear_calls == 0
    assert catalog.find_by_path(str(a.resolve())) is not None
    preserved = catalog.find_by_path(str(b.resolve()))
    assert preserved is not None and preserved.status == "ok"
    assert VectorStore("test-model", config).count_by_file(str(b.resolve())) > 0
    assert FileSystem(config).read_sync_journal("test-model")["kind"] == "reindex"
    catalog.close()

    monkeypatch.setattr(synchronizer._file_system, "get_file_info", original_info)
    recovered, _ = _synchronizer(tmp_path)
    recovered.synchronize(first)
    assert FileSystem(config).read_sync_journal("test-model") is None


def test_syn_001_real_uses_default_model(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    root = tmp_path / "real"
    path = _write(
        root / "real.txt",
        "La autenticación multifactor agrega una capa de protección a las cuentas.",
    )
    synchronizer = IndexSynchronizer(
        Config.DEFAULT_MODEL,
        config.get_chunk_size(),
        config.get_chunk_overlap(),
        config,
    )

    first = synchronizer.synchronize(root)
    second = synchronizer.synchronize(root)

    catalog = _catalog(Config.DEFAULT_MODEL, config)
    file = catalog.find_by_path(str(path.resolve()))
    assert first["files_indexed"] == 1
    assert second["files_indexed"] == 0
    assert file is not None and file.status == "ok"
    assert VectorStore(
        Config.DEFAULT_MODEL, config
    ).count_by_file(str(path.resolve())) > 0
    catalog.close()


class EventRecordingHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.events: list[tuple[str, dict[str, object]]] = []

    def emit(self, record: logging.LogRecord) -> None:
        event = getattr(record, "progress_event", None)
        fields = getattr(record, "progress_fields", {})
        if isinstance(event, str) and isinstance(fields, dict):
            self.events.append((event, dict(fields)))


class BrokenProgressHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        raise RuntimeError("renderer failed")


def test_ux_004_to_006_progress_has_real_categories_without_extra_scan(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "progress"
    unchanged = _write(root / "unchanged.txt", "Contenido sin cambios.")
    modified = _write(root / "modified.txt", "Contenido anterior.")
    synchronizer, _ = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    modified.write_text("Contenido realmente modificado.", encoding="utf-8")
    _write(root / "new.txt", "Documento nuevo.")
    _write(root / "empty.txt", "")
    _write(root / "corrupt.pdf", b"not-a-pdf")
    calls_before = len(fake_embeddings.batch_calls)
    original_list = synchronizer._file_system.list_files
    scan_calls = 0

    def counted_list(*args: object, **kwargs: object) -> FileScanResult:
        nonlocal scan_calls
        scan_calls += 1
        return original_list(*args, **kwargs)

    monkeypatch.setattr(synchronizer._file_system, "list_files", counted_list)
    handler = EventRecordingHandler()
    logger = logging.getLogger(PROGRESS_LOGGER_NAME)
    logger.addHandler(handler)
    try:
        counters = synchronizer.synchronize(root)
    finally:
        logger.removeHandler(handler)

    outcomes = [
        fields["outcome"]
        for event, fields in handler.events
        if event == "file_finished"
    ]
    stages = {
        fields["stage"]
        for event, fields in handler.events
        if event == "stage_started"
    }
    assert scan_calls == 1
    assert set(outcomes) == {"new", "modified", "unchanged", "skipped", "failed"}
    assert stages == {"extraction", "chunking", "embeddings", "index_update"}
    assert handler.events[0][0] == "synchronization_started"
    assert handler.events[-1][0] == "synchronization_finished"
    assert counters["files_scanned"] == 5
    assert counters["files_indexed"] == 2
    assert counters["files_failed"] == 1
    assert len(fake_embeddings.batch_calls) == calls_before + 2
    assert unchanged.exists()


def test_ux_006_mtime_only_is_reported_unchanged(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "mtime-progress"
    path = _write(root / "stable.txt", "Contenido estable.")
    synchronizer, config = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    catalog = _catalog("test-model", config)
    previous = catalog.find_by_path(str(path.resolve()))
    catalog.close()
    os.utime(path, (previous.mtime + 10, previous.mtime + 10))
    calls_before = len(fake_embeddings.batch_calls)
    handler = EventRecordingHandler()
    logger = logging.getLogger(PROGRESS_LOGGER_NAME)
    logger.addHandler(handler)
    try:
        synchronizer.synchronize(root)
    finally:
        logger.removeHandler(handler)

    outcomes = [
        fields["outcome"]
        for event, fields in handler.events
        if event == "file_finished"
    ]
    assert outcomes == ["unchanged"]
    assert len(fake_embeddings.batch_calls) == calls_before


def test_ux_007_reindex_reports_reconstructed_documents(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "reindex-progress"
    _write(root / "document.txt", "Documento reconstruido.")
    synchronizer, _ = _synchronizer(tmp_path)
    synchronizer.synchronize(root)
    handler = EventRecordingHandler()
    logger = logging.getLogger(PROGRESS_LOGGER_NAME)
    logger.addHandler(handler)
    try:
        synchronizer.reindex(root)
    finally:
        logger.removeHandler(handler)

    outcomes = [
        fields["outcome"]
        for event, fields in handler.events
        if event == "file_finished"
    ]
    assert outcomes == ["reindexed"]


def test_ux_013_renderer_error_does_not_interrupt_synchronization(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "renderer-failure"
    path = _write(root / "valid.txt", "Documento válido.")
    synchronizer, config = _synchronizer(tmp_path)
    logger = logging.getLogger(PROGRESS_LOGGER_NAME)
    broken = BrokenProgressHandler()
    logger.addHandler(broken)
    try:
        counters = synchronizer.synchronize(root)
    finally:
        logger.removeHandler(broken)

    catalog = _catalog("test-model", config)
    assert counters["files_indexed"] == 1
    assert catalog.find_by_path(str(path.resolve())).status == "ok"
    catalog.close()


def test_ux_017_progress_is_optional_and_logger_is_isolated(
    tmp_path: Path,
    fake_embeddings: type[DeterministicEmbeddingModel],
) -> None:
    root = tmp_path / "without-progress-handler"
    _write(root / "valid.txt", "Documento sin consumidor de progreso.")
    synchronizer, _ = _synchronizer(tmp_path)
    logger = logging.getLogger(PROGRESS_LOGGER_NAME)

    counters = synchronizer.synchronize(root)

    assert counters["files_indexed"] == 1
    assert logger.propagate is False
