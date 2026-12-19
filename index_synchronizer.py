import logging
import os
import time
from collections.abc import Iterable, Mapping, Sequence
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from catalog.index_metadata import IndexMetadata
from catalog.scanned_files import ScanRegistry
from catalog.sync_runs import SyncHistory
from catalog.tracked_files import FileCatalog
from config import Config
from document_processing.document_processor import DocumentProcessor
from document_processing.text_chunker import TextChunker
from embedding_model import EmbeddingModel
from file_system import FileInfo, FileScanResult, FileSystem
from models.chunk_model import ChunkModel
from models.file_model import FileModel
from models.metadata_model import MetadataModel
from vector_store import VectorStore


PROGRESS_LOGGER_NAME = "semantic_search.progress"
_progress_logger = logging.getLogger(PROGRESS_LOGGER_NAME)
_progress_logger.setLevel(logging.DEBUG)
_progress_logger.propagate = False
if not _progress_logger.handlers:
    _progress_logger.addHandler(logging.NullHandler())


class _FileChanged(Exception):
    pass


class IndexSynchronizer:
    EMBEDDING_BATCH_SIZE = 32
    SCHEMA_VERSION = 1

    def __init__(
        self,
        model: str,
        chunk_size: int,
        chunk_overlap: int,
        config: Config | None = None,
        embedding_model: EmbeddingModel | None = None,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise ValueError("model must be a non-empty string")
        self._model = model.strip()
        self._chunk_size = self._validate_chunk_size(chunk_size)
        self._chunk_overlap = self._validate_chunk_overlap(
            chunk_overlap,
            self._chunk_size,
        )
        self._config = config or Config()
        self._file_system = FileSystem(self._config)
        self._embedding_model = (
            embedding_model
            if embedding_model is not None
            else EmbeddingModel(self._model)
        )
        self._validate_embedding_model()
        self._vector_store = VectorStore(self._model, self._config)

    def _validate_embedding_model(self) -> None:
        get_name = getattr(self._embedding_model, "get_model_name", None)
        if callable(get_name) and get_name() != self._model:
            raise ValueError(
                "Embedding model does not match the synchronizer model"
            )

    def synchronize(
        self,
        path: str | os.PathLike[str],
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: Iterable[str] | str | None = None,
    ) -> dict[str, int]:
        scope = self._normalize_scope(path, recursive, max_depth, extensions)
        return self._run(scope, force_reindex=False)

    def reindex(
        self,
        path: str | os.PathLike[str],
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: Iterable[str] | str | None = None,
    ) -> dict[str, int]:
        scope = self._normalize_scope(path, recursive, max_depth, extensions)
        return self._run(scope, force_reindex=True)

    def _run(
        self,
        scope: dict[str, Any],
        *,
        force_reindex: bool,
    ) -> dict[str, int]:
        started = time.perf_counter()
        succeeded = False
        self._emit_event(
            "synchronization_started",
            mode="reindex" if force_reindex else "sync",
            model=self._model,
            path=scope["path"],
        )
        counters = self._empty_counters()
        try:
            with self._file_system.model_write_lock(self._model):
                catalog = FileCatalog(self._model, self._config)
                scan_registry = ScanRegistry(self._model, self._config)
                metadata = IndexMetadata(self._model, self._config)
                history = SyncHistory(self._model, self._config)
                try:
                    recovered = self._recover_journal(
                        catalog,
                        scan_registry,
                        metadata,
                        scope,
                    )
                    self._merge_counters(counters, recovered)

                    reindex_required = force_reindex or self._requires_reindex(
                        catalog, metadata
                    )
                    if reindex_required:
                        run_counters = self._execute_reindex(
                            catalog,
                            scan_registry,
                            metadata,
                            history,
                            scope,
                        )
                    else:
                        run_counters = self._execute_synchronize(
                            catalog,
                            scan_registry,
                            metadata,
                            history,
                            scope,
                        )
                    self._merge_counters(counters, run_counters)
                    succeeded = True
                    return counters
                finally:
                    history.close()
                    metadata.close()
                    scan_registry.close()
                    catalog.close()
        finally:
            self._emit_event(
                "synchronization_finished",
                mode="reindex" if force_reindex else "sync",
                duration=time.perf_counter() - started,
                counters=dict(counters),
                success=succeeded,
            )

    def _execute_synchronize(
        self,
        catalog: FileCatalog,
        scan_registry: ScanRegistry,
        metadata: IndexMetadata,
        history: SyncHistory,
        scope: dict[str, Any],
    ) -> dict[str, int]:
        run_id, started_at = self._start_run(metadata, history)
        counters = self._empty_counters()
        scan = self._file_system.list_files(
            scope["path"],
            scope["recursive"],
            scope["max_depth"],
            scope["extensions"] or None,
        )
        self._validate_scan_result(scan)
        self._emit_event(
            "files_discovered",
            detected=len(scan.files),
            total=len(scan.files),
        )
        scan_registry.start_scan()
        scan_registry.mark_as_scanned(scan.files)

        for position, file_path in enumerate(scan.files, start=1):
            counters["files_scanned"] += 1
            outcome = self._process_observed_file(
                catalog,
                file_path,
                position=position,
                total=len(scan.files),
            )
            counters["files_indexed"] += outcome["indexed"]
            counters["files_failed"] += outcome["failed"]

        if scan.is_complete:
            deleted = scan_registry.find_deleted_files(
                scope["path"],
                self._effective_max_depth(scope),
                scope["extensions"] or None,
            )
            for file_path in deleted:
                self._delete_file(catalog, file_path)
                counters["files_deleted"] += 1
                self._emit_event(
                    "file_deleted",
                    path=file_path,
                    outcome="deleted",
                )

        self._save_index_configuration(metadata, started_at)
        history.finish(run_id, counters)
        return counters

    def _execute_reindex(
        self,
        catalog: FileCatalog,
        scan_registry: ScanRegistry,
        metadata: IndexMetadata,
        history: SyncHistory,
        scope: dict[str, Any],
        existing_journal: Mapping[str, Any] | None = None,
    ) -> dict[str, int]:
        run_id, started_at = self._start_run(metadata, history)
        counters = self._empty_counters()
        scan = self._file_system.list_files(
            scope["path"],
            scope["recursive"],
            scope["max_depth"],
            scope["extensions"] or None,
        )
        self._validate_scan_result(scan)
        inventory = catalog.list_all()
        inventory_paths = {file.path for file in inventory}
        if existing_journal is not None:
            inventory_paths.update(
                self._validate_journal_paths(existing_journal.get("inventory", []))
            )
        all_paths = sorted(inventory_paths | set(scan.files), key=os.path.normcase)

        journal = dict(existing_journal or self._new_reindex_journal(scope))
        journal["kind"] = "reindex"
        journal["model"] = self._model
        journal["chunk_size"] = self._chunk_size
        journal["chunk_overlap"] = self._chunk_overlap
        journal["schema_version"] = self.SCHEMA_VERSION
        journal["scope"] = self._journal_scope(scope)
        journal["inventory"] = sorted(inventory_paths, key=os.path.normcase)
        journal["current_file"] = None
        self._file_system.write_sync_journal(self._model, journal)

        accessible_paths: list[tuple[str, FileInfo]] = []
        missing_paths: list[str] = []
        for file_path in all_paths:
            try:
                info = self._file_system.get_file_info(file_path)
            except FileNotFoundError:
                missing_paths.append(file_path)
            except (PermissionError, OSError) as error:
                raise PermissionError(
                    f"Cannot rebuild inaccessible file '{file_path}'"
                ) from error
            else:
                accessible_paths.append((file_path, info))

        if not scan.is_complete:
            raise RuntimeError(
                "Cannot rebuild the index after an incomplete directory scan"
            )

        self._vector_store.clear()
        scan_registry.start_scan()
        scan_registry.mark_as_scanned(scan.files)
        total = len(accessible_paths) + len(missing_paths)
        self._emit_event(
            "files_discovered",
            detected=len(scan.files),
            total=total,
        )

        for position, (file_path, info) in enumerate(
            accessible_paths, start=1
        ):
            counters["files_scanned"] += 1
            journal["current_file"] = self._new_file_update_entry(
                file_path,
                previous_hash=(
                    next(
                        (file.hash for file in inventory if file.path == file_path),
                        None,
                    )
                ),
                target_hash=None,
                target_chunk_count=0,
                target_status="ok",
                reason=None,
            )
            self._file_system.write_sync_journal(self._model, journal)
            outcome = self._process_observed_file(
                catalog,
                file_path,
                position=position,
                total=total,
                force=True,
                initial_info=info,
                journal=journal,
            )
            counters["files_indexed"] += outcome["indexed"]
            counters["files_failed"] += outcome["failed"]
            journal["current_file"] = None
            self._file_system.write_sync_journal(self._model, journal)

        for position, file_path in enumerate(
            missing_paths, start=len(accessible_paths) + 1
        ):
            journal["current_file"] = {
                "kind": "file_delete",
                "path": file_path,
            }
            self._file_system.write_sync_journal(self._model, journal)
            self._delete_file(catalog, file_path, journal=journal)
            journal["current_file"] = None
            self._file_system.write_sync_journal(self._model, journal)
            counters["files_deleted"] += 1
            self._emit_event(
                "file_deleted",
                path=file_path,
                outcome="deleted",
                position=position,
                total=total,
            )

        self._verify_reindexed_catalog(catalog)
        self._save_index_configuration(metadata, started_at)
        self._file_system.delete_sync_journal(self._model)
        history.finish(run_id, counters)
        return counters

    def _recover_journal(
        self,
        catalog: FileCatalog,
        scan_registry: ScanRegistry,
        metadata: IndexMetadata,
        requested_scope: dict[str, Any],
    ) -> dict[str, int]:
        journal = self._file_system.read_sync_journal(self._model)
        if journal is None:
            return self._empty_counters()
        kind = journal.get("kind")
        if kind == "file_update":
            self._validate_journal_model(journal)
            counters = self._empty_counters()
            file_path = self._validate_journal_path(journal)
            counters["files_scanned"] = 1
            self._emit_event("files_discovered", detected=1, total=1)
            try:
                outcome = self._process_observed_file(
                    catalog,
                    file_path,
                    position=1,
                    total=1,
                    force=True,
                )
            except (PermissionError, FileNotFoundError):
                if not self._file_system.exists(file_path):
                    self._delete_file(catalog, file_path)
                    counters["files_deleted"] = 1
                else:
                    raise
            else:
                counters["files_indexed"] = outcome["indexed"]
                counters["files_failed"] = outcome["failed"]
            return counters
        if kind == "file_delete":
            self._validate_journal_model(journal)
            file_path = self._validate_journal_path(journal)
            counters = self._empty_counters()
            counters["files_scanned"] = 1
            self._emit_event("files_discovered", detected=1, total=1)
            if self._file_system.exists(file_path):
                outcome = self._process_observed_file(
                    catalog,
                    file_path,
                    position=1,
                    total=1,
                    force=True,
                )
                counters["files_indexed"] = outcome["indexed"]
                counters["files_failed"] = outcome["failed"]
            else:
                self._delete_file(catalog, file_path)
                counters["files_deleted"] = 1
                self._emit_event(
                    "file_deleted",
                    path=file_path,
                    outcome="deleted",
                )
            return counters
        if kind == "reindex":
            scope = self._scope_from_journal(journal, requested_scope)
            return self._execute_recovered_reindex(
                catalog,
                scan_registry,
                metadata,
                scope,
                journal,
            )
        raise RuntimeError(f"Unsupported synchronization journal kind: {kind!r}")

    def _process_observed_file(
        self,
        catalog: FileCatalog,
        file_path: str,
        *,
        position: int,
        total: int,
        force: bool = False,
        initial_info: FileInfo | None = None,
        journal: dict[str, Any] | None = None,
    ) -> dict[str, int | str]:
        started = time.perf_counter()
        self._emit_event(
            "file_started",
            path=file_path,
            position=position,
            total=total,
            force=force,
        )
        try:
            outcome = self._synchronize_file(
                catalog,
                file_path,
                force=force,
                initial_info=initial_info,
                journal=journal,
            )
        except Exception:
            self._emit_event(
                "file_finished",
                path=file_path,
                position=position,
                total=total,
                outcome="failed",
                duration=time.perf_counter() - started,
                success=False,
            )
            raise
        self._emit_event(
            "file_finished",
            path=file_path,
            position=position,
            total=total,
            outcome=outcome["outcome"],
            chunk_count=outcome["chunk_count"],
            duration=time.perf_counter() - started,
            success=True,
        )
        return outcome

    def _execute_recovered_reindex(
        self,
        catalog: FileCatalog,
        scan_registry: ScanRegistry,
        metadata: IndexMetadata,
        scope: dict[str, Any],
        journal: Mapping[str, Any],
    ) -> dict[str, int]:
        self._validate_journal_model(journal)
        history = SyncHistory(self._model, self._config)
        try:
            return self._execute_reindex(
                catalog,
                scan_registry,
                metadata,
                history,
                scope,
                existing_journal=journal,
            )
        finally:
            history.close()

    def _synchronize_file(
        self,
        catalog: FileCatalog,
        file_path: str,
        *,
        force: bool = False,
        initial_info: FileInfo | None = None,
        journal: dict[str, Any] | None = None,
    ) -> dict[str, int | str]:
        previous = catalog.find_by_path(file_path)
        try:
            info = initial_info or self._file_system.get_file_info(file_path)
        except (PermissionError, OSError) as error:
            if isinstance(error, FileNotFoundError):
                raise
            return self._save_document_error(
                catalog,
                file_path,
                previous,
                error,
                status="error",
                reason="locked",
                journal=journal,
            )

        if not force and previous is not None and not previous.is_modified(
            info.size, info.mtime
        ):
            count = self._vector_store.count_by_file(file_path)
            if previous.status == "ok" and count == previous.chunk_count:
                return self._file_outcome("unchanged")
            if previous.status != "ok" and not previous.needs_retry():
                return self._file_outcome(
                    "skipped" if previous.status == "skipped" else "unchanged"
                )

        if info.size > self._config.get_max_file_size():
            return self._save_document_error(
                catalog,
                file_path,
                previous,
                ValueError(
                    f"File exceeds maximum size of "
                    f"{self._config.get_max_file_size()} bytes"
                ),
                status="skipped",
                reason="too_large",
                info=info,
                content_hash=None,
                journal=journal,
            )

        content_hash = self._file_system.calculate_hash(file_path)
        if (
            not force
            and previous is not None
            and previous.hash is not None
            and previous.has_same_content(content_hash)
        ):
            catalog.update_modification_data(file_path, info.size, info.mtime)
            return self._file_outcome("unchanged")

        try:
            chunks = self._build_chunks(file_path)
        except (PermissionError, FileNotFoundError) as error:
            return self._save_document_error(
                catalog,
                file_path,
                previous,
                error,
                status="error",
                reason="locked",
                info=info,
                content_hash=content_hash,
                journal=journal,
            )
        except UnicodeError as error:
            return self._save_document_error(
                catalog,
                file_path,
                previous,
                error,
                status="skipped",
                reason="garbled",
                info=info,
                content_hash=content_hash,
                journal=journal,
            )
        except Exception as error:
            status, reason = self._classify_document_error(error)
            return self._save_document_error(
                catalog,
                file_path,
                previous,
                error,
                status=status,
                reason=reason,
                info=info,
                content_hash=content_hash,
                journal=journal,
            )

        if not chunks:
            reason = "empty" if info.size == 0 else "no_text"
            return self._save_document_error(
                catalog,
                file_path,
                previous,
                ValueError(reason),
                status="skipped",
                reason=reason,
                info=info,
                content_hash=content_hash,
                journal=journal,
            )

        with self._progress_stage(file_path, "embeddings", count=len(chunks)):
            self._generate_embeddings(chunks)
        self._ensure_file_is_stable(file_path, info, content_hash)
        file_model = self._indexed_file_model(
            file_path,
            info,
            content_hash,
            len(chunks),
        )
        entry = self._new_file_update_entry(
            file_path,
            previous_hash=previous.hash if previous else None,
            target_hash=content_hash,
            target_chunk_count=len(chunks),
            target_status="ok",
            reason=None,
        )
        self._write_operation_journal(journal, entry)
        with self._progress_stage(file_path, "index_update", count=len(chunks)):
            self._replace_chunks(file_path, chunks)
            self._save_file_model(catalog, file_model)
        self._finish_operation_journal(journal)
        outcome = "reindexed" if force else (
            "modified" if previous is not None else "new"
        )
        return self._file_outcome(outcome, indexed=1, chunk_count=len(chunks))

    def _save_document_error(
        self,
        catalog: FileCatalog,
        file_path: str,
        previous: FileModel | None,
        error: Exception,
        *,
        status: str,
        reason: str,
        info: FileInfo | None = None,
        content_hash: str | None = None,
        journal: dict[str, Any] | None = None,
    ) -> dict[str, int | str]:
        if info is None:
            if previous is not None:
                info = FileInfo(
                    path=previous.path,
                    extension=previous.ext,
                    size=previous.size,
                    mtime=previous.mtime,
                )
            else:
                info = FileInfo(
                    path=str(Path(file_path).resolve()),
                    extension=Path(file_path).suffix.lower(),
                    size=0,
                    mtime=0.0,
                )
        file_model = FileModel(
            path=info.path,
            dir=str(Path(info.path).parent),
            ext=info.extension,
            size=info.size,
            mtime=info.mtime,
            hash=content_hash if content_hash is not None else (
                previous.hash if previous is not None else None
            ),
            chunk_count=0,
            status=status,
            reason=reason,
            detail=f"{type(error).__name__}: {error}",
            indexed_at=self._utc_now(),
        )
        entry = self._new_file_update_entry(
            file_path,
            previous_hash=previous.hash if previous else None,
            target_hash=file_model.hash,
            target_chunk_count=0,
            target_status=status,
            reason=reason,
        )
        self._write_operation_journal(journal, entry)
        self._vector_store.delete_by_file(file_path)
        if self._vector_store.count_by_file(file_path) != 0:
            raise RuntimeError(f"Could not remove all chunks for '{file_path}'")
        self._save_file_model(catalog, file_model)
        self._finish_operation_journal(journal)
        return {
            "indexed": 0,
            "failed": 1 if status == "error" else 0,
            "outcome": "failed" if status == "error" else "skipped",
            "chunk_count": 0,
        }

    def _delete_file(
        self,
        catalog: FileCatalog,
        file_path: str,
        *,
        journal: dict[str, Any] | None = None,
    ) -> None:
        entry = {
            "operation_id": uuid4().hex,
            "kind": "file_delete",
            "model": self._model,
            "path": file_path,
            "started_at": self._utc_now(),
        }
        self._write_operation_journal(journal, entry)
        self._vector_store.delete_by_file(file_path)
        if self._vector_store.count_by_file(file_path) != 0:
            raise RuntimeError(f"Could not remove all chunks for '{file_path}'")
        catalog.delete_by_path(file_path)
        self._finish_operation_journal(journal)

    def _build_chunks(self, file_path: str) -> list[ChunkModel]:
        processor = DocumentProcessor(
            self._chunk_size,
            self._chunk_overlap,
            self._config,
        )
        with self._progress_stage(file_path, "extraction"):
            original = processor.process(file_path)
        if not original:
            return []
        chunker = TextChunker(self._chunk_size, self._chunk_overlap)
        result: list[ChunkModel] = []
        with self._progress_stage(file_path, "chunking", count=len(original)):
            for chunk in original:
                metadata: dict[str, object] = {
                    "file_path": chunk.file_path,
                    "chunk_index_start": len(result),
                }
                if chunk.page is not None:
                    metadata["page"] = chunk.page
                if chunk.slide is not None:
                    metadata["slide"] = chunk.slide
                if chunk.section is not None:
                    metadata["section"] = chunk.section
                result.extend(
                    chunker.split(
                        chunk.text,
                        metadata,
                        token_counter=self._embedding_model.count_tokens,
                        max_tokens=self._embedding_model.get_max_tokens(),
                    )
                )
        for expected_index, chunk in enumerate(result):
            if chunk.chunk_index != expected_index:
                raise RuntimeError("Token-aware chunks are not consecutively indexed")
        return result

    def _generate_embeddings(self, chunks: Sequence[ChunkModel]) -> None:
        for start in range(0, len(chunks), self.EMBEDDING_BATCH_SIZE):
            batch = chunks[start : start + self.EMBEDDING_BATCH_SIZE]
            vectors = self._embedding_model.encode_batch(
                [chunk.text for chunk in batch],
                input_type="passage",
            )
            if len(vectors) != len(batch):
                raise RuntimeError(
                    "Embedding model returned a different number of vectors"
                )
            for chunk, vector in zip(batch, vectors):
                chunk.embedding = vector
                chunk.validate()

    def _replace_chunks(
        self,
        file_path: str,
        chunks: Sequence[ChunkModel],
    ) -> None:
        self._vector_store.delete_by_file(file_path)
        for start in range(0, len(chunks), self.EMBEDDING_BATCH_SIZE):
            self._vector_store.add_chunks(
                chunks[start : start + self.EMBEDDING_BATCH_SIZE]
            )
        if self._vector_store.count_by_file(file_path) != len(chunks):
            raise RuntimeError(
                f"Vector store did not persist all chunks for '{file_path}'"
            )

    def _verify_reindexed_catalog(self, catalog: FileCatalog) -> None:
        for file in catalog.list_all():
            count = self._vector_store.count_by_file(file.path)
            expected = file.chunk_count if file.status == "ok" else 0
            if count != expected:
                raise RuntimeError(
                    f"Inconsistent vector count for '{file.path}': "
                    f"expected {expected}, found {count}"
                )

    def _requires_reindex(
        self,
        catalog: FileCatalog,
        metadata: IndexMetadata,
    ) -> bool:
        stored_model = metadata.get_value("model")
        stored_size = metadata.get_value("chunk_size")
        stored_overlap = metadata.get_value("chunk_overlap")
        if stored_model is None or stored_size is None or stored_overlap is None:
            return bool(catalog.list_all())
        try:
            stored = MetadataModel(
                model=stored_model,
                schema_version=self.SCHEMA_VERSION,
                last_run_started_at=metadata.get_value("last_run_started_at"),
                chunk_size=int(stored_size),
                chunk_overlap=int(stored_overlap),
            )
        except (TypeError, ValueError) as error:
            raise RuntimeError("Stored index metadata is invalid") from error
        return stored.requires_reindex(
            self._model,
            self._chunk_size,
            self._chunk_overlap,
        )

    def _start_run(
        self,
        metadata: IndexMetadata,
        history: SyncHistory,
    ) -> tuple[int, str]:
        run_id = history.start()
        started_at = self._utc_now()
        metadata.set_value("last_run_started_at", started_at)
        return run_id, started_at

    def _save_index_configuration(
        self,
        metadata: IndexMetadata,
        started_at: str,
    ) -> None:
        metadata.set_value("model", self._model)
        metadata.set_value("schema_version", self.SCHEMA_VERSION)
        metadata.set_value("chunk_size", self._chunk_size)
        metadata.set_value("chunk_overlap", self._chunk_overlap)
        metadata.set_value("last_run_started_at", started_at)

    @staticmethod
    def _save_file_model(catalog: FileCatalog, file: FileModel) -> None:
        if file.status == "ok":
            catalog.save_indexed(file)
        elif file.status == "skipped":
            catalog.save_skipped(file)
        else:
            catalog.save_error(file)

    def _indexed_file_model(
        self,
        file_path: str,
        info: FileInfo,
        content_hash: str,
        chunk_count: int,
    ) -> FileModel:
        return FileModel(
            path=file_path,
            dir=str(Path(info.path).parent),
            ext=info.extension,
            size=info.size,
            mtime=info.mtime,
            hash=content_hash,
            chunk_count=chunk_count,
            status="ok",
            reason=None,
            detail=None,
            indexed_at=self._utc_now(),
        )

    def _ensure_file_is_stable(
        self,
        file_path: str,
        initial_info: FileInfo,
        initial_hash: str,
    ) -> None:
        current_info = self._file_system.get_file_info(file_path)
        if (
            current_info.size != initial_info.size
            or current_info.mtime != initial_info.mtime
            or self._file_system.calculate_hash(file_path) != initial_hash
        ):
            raise _FileChanged(
                f"File '{file_path}' changed while it was being processed"
            )

    def _write_operation_journal(
        self,
        reindex_journal: dict[str, Any] | None,
        entry: Mapping[str, Any],
    ) -> None:
        if reindex_journal is None:
            self._file_system.write_sync_journal(self._model, dict(entry))
            return
        reindex_journal["current_file"] = dict(entry)
        self._file_system.write_sync_journal(self._model, reindex_journal)

    def _finish_operation_journal(
        self,
        reindex_journal: dict[str, Any] | None,
    ) -> None:
        if reindex_journal is None:
            self._file_system.delete_sync_journal(self._model)
            return
        reindex_journal["current_file"] = None
        self._file_system.write_sync_journal(self._model, reindex_journal)

    def _new_file_update_entry(
        self,
        file_path: str,
        *,
        previous_hash: str | None,
        target_hash: str | None,
        target_chunk_count: int,
        target_status: str,
        reason: str | None,
    ) -> dict[str, Any]:
        return {
            "operation_id": uuid4().hex,
            "kind": "file_update",
            "model": self._model,
            "path": file_path,
            "previous_hash": previous_hash,
            "target_hash": target_hash,
            "target_chunk_count": target_chunk_count,
            "target_status": target_status,
            "reason": reason,
            "chunk_size": self._chunk_size,
            "chunk_overlap": self._chunk_overlap,
            "started_at": self._utc_now(),
        }

    def _new_reindex_journal(self, scope: dict[str, Any]) -> dict[str, Any]:
        return {
            "operation_id": uuid4().hex,
            "kind": "reindex",
            "model": self._model,
            "chunk_size": self._chunk_size,
            "chunk_overlap": self._chunk_overlap,
            "schema_version": self.SCHEMA_VERSION,
            "scope": self._journal_scope(scope),
            "started_at": self._utc_now(),
            "inventory": [],
            "current_file": None,
        }

    def _validate_journal_model(self, journal: Mapping[str, Any]) -> None:
        if journal.get("model") != self._model:
            raise RuntimeError("Synchronization journal belongs to another model")

    def _validate_journal_path(self, journal: Mapping[str, Any]) -> str:
        self._validate_journal_model(journal)
        path = journal.get("path")
        if not isinstance(path, str) or not path:
            raise RuntimeError("Synchronization journal has no valid path")
        return path

    @staticmethod
    def _validate_journal_paths(value: object) -> list[str]:
        if not isinstance(value, list) or any(
            not isinstance(path, str) or not path for path in value
        ):
            raise RuntimeError("Synchronization journal has an invalid inventory")
        return value

    def _scope_from_journal(
        self,
        journal: Mapping[str, Any],
        fallback: dict[str, Any],
    ) -> dict[str, Any]:
        scope = journal.get("scope")
        if not isinstance(scope, Mapping):
            return fallback
        path = scope.get("path")
        recursive = scope.get("recursive")
        max_depth = scope.get("max_depth")
        extensions = scope.get("extensions")
        return self._normalize_scope(path, recursive, max_depth, extensions)

    @staticmethod
    def _journal_scope(scope: dict[str, Any]) -> dict[str, Any]:
        return {
            "path": scope["path"],
            "recursive": scope["recursive"],
            "max_depth": scope["max_depth"],
            "extensions": list(scope["extensions"]),
        }

    @staticmethod
    def _classify_document_error(error: Exception) -> tuple[str, str]:
        if isinstance(error, PermissionError):
            return "error", "locked"
        if isinstance(error, FileNotFoundError):
            return "error", "locked"
        message = str(error).lower()
        name = type(error).__name__.lower()
        if "encrypt" in message or "password" in message or "encrypted" in name:
            return "error", "encrypted"
        if isinstance(error, UnicodeError) or "garbled" in message:
            return "skipped", "garbled"
        corrupt_indicators = (
            "badzipfile",
            "filedataerror",
            "packagenotfounderror",
            "invalidfile",
            "corrupt",
            "not a zip",
            "failed to open",
        )
        if any(
            indicator in name or indicator in message
            for indicator in corrupt_indicators
        ):
            return "error", "corrupt"
        if isinstance(error, OSError) and (
            "lock" in message
            or "permission" in message
            or "access" in message
        ):
            return "error", "locked"
        return "error", "unexpected"

    def _normalize_scope(
        self,
        path: object,
        recursive: object,
        max_depth: object,
        extensions: object,
    ) -> dict[str, Any]:
        if not isinstance(recursive, bool):
            raise ValueError("recursive must be a boolean")
        if max_depth is not None and (
            not isinstance(max_depth, int)
            or isinstance(max_depth, bool)
            or max_depth < 0
        ):
            raise ValueError("max_depth must be zero or greater")
        if not isinstance(path, (str, os.PathLike)):
            raise TypeError("path must be a filesystem path")
        normalized_path = str(Path(path).expanduser().resolve())
        normalized_extensions = self._normalize_extensions(extensions)
        return {
            "path": normalized_path,
            "recursive": recursive,
            "max_depth": max_depth,
            "extensions": normalized_extensions,
        }

    @staticmethod
    def _normalize_extensions(
        extensions: object,
    ) -> tuple[str, ...]:
        if extensions is None:
            return ()
        if isinstance(extensions, str):
            values = extensions.split(",")
        elif isinstance(extensions, Iterable):
            values = extensions
        else:
            raise TypeError("extensions must be a string or iterable of strings")
        result = []
        for extension in values:
            if not isinstance(extension, str):
                raise TypeError("extensions must contain strings")
            normalized = extension.strip().lower()
            if not normalized:
                continue
            result.append(
                normalized if normalized.startswith(".") else f".{normalized}"
            )
        return tuple(dict.fromkeys(result))

    @staticmethod
    def _effective_max_depth(scope: dict[str, Any]) -> int | None:
        if scope["max_depth"] is not None:
            return scope["max_depth"]
        return None if scope["recursive"] else 0

    @staticmethod
    def _validate_scan_result(scan: FileScanResult) -> None:
        if not isinstance(scan.files, list) or not isinstance(
            scan.errors, list
        ):
            raise RuntimeError("FileSystem returned an invalid scan result")

    @staticmethod
    def _empty_counters() -> dict[str, int]:
        return {
            "files_scanned": 0,
            "files_indexed": 0,
            "files_deleted": 0,
            "files_failed": 0,
        }

    @staticmethod
    def _file_outcome(
        outcome: str,
        *,
        indexed: int = 0,
        failed: int = 0,
        chunk_count: int = 0,
    ) -> dict[str, int | str]:
        return {
            "indexed": indexed,
            "failed": failed,
            "outcome": outcome,
            "chunk_count": chunk_count,
        }

    @contextmanager
    def _progress_stage(
        self,
        file_path: str,
        stage: str,
        *,
        count: int | None = None,
    ):
        started = time.perf_counter()
        self._emit_event(
            "stage_started",
            path=file_path,
            stage=stage,
            count=count,
        )
        try:
            yield
        except BaseException:
            self._emit_event(
                "stage_finished",
                path=file_path,
                stage=stage,
                count=count,
                duration=time.perf_counter() - started,
                success=False,
            )
            raise
        else:
            self._emit_event(
                "stage_finished",
                path=file_path,
                stage=stage,
                count=count,
                duration=time.perf_counter() - started,
                success=True,
            )

    @staticmethod
    def _emit_event(event: str, **fields: object) -> None:
        try:
            _progress_logger.info(
                event,
                extra={"progress_event": event, "progress_fields": fields},
            )
        except Exception:
            pass

    @staticmethod
    def _merge_counters(
        target: dict[str, int],
        source: Mapping[str, int],
    ) -> None:
        for key in target:
            target[key] += source[key]

    @staticmethod
    def _validate_chunk_size(value: int) -> int:
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValueError("chunk_size must be greater than zero")
        return value

    @staticmethod
    def _validate_chunk_overlap(value: int, chunk_size: int) -> int:
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or not 0 <= value < chunk_size
        ):
            raise ValueError(
                "chunk_overlap must be zero or greater and less than chunk_size"
            )
        return value

    @staticmethod
    def _utc_now() -> str:
        return datetime.now(timezone.utc).isoformat()
