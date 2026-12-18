import hashlib
import json
import os
import threading
from contextlib import contextmanager
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from config import Config


@dataclass(frozen=True)
class FileInfo:
    path: str
    extension: str
    size: int
    mtime: float

    @property
    def ext(self) -> str:
        return self.extension


@dataclass(frozen=True)
class FileSystemError:
    path: str
    reason: str
    detail: str


@dataclass
class FileScanResult:
    files: list[str]
    errors: list[FileSystemError]
    is_complete: bool

    @property
    def complete(self) -> bool:
        return self.is_complete


class FileSystem:
    HASH_BLOCK_SIZE = 1024 * 1024
    _thread_locks: dict[str, threading.Lock] = {}
    _thread_locks_guard = threading.Lock()

    def __init__(self, config: Config | None = None) -> None:
        self._config = config or Config()
        self._storage_path = self._normalize_path(
            self._config.get_storage_base_path()
        )

    def list_files(
        self,
        path: str | os.PathLike[str],
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: str | Iterable[str] | None = None,
    ) -> FileScanResult:
        if max_depth is not None and (
            not isinstance(max_depth, int) or isinstance(max_depth, bool) or max_depth < 0
        ):
            raise ValueError("max_depth must be zero or greater")

        unresolved_root = Path(path).expanduser()
        if not unresolved_root.is_absolute():
            unresolved_root = Path.cwd() / unresolved_root
        if unresolved_root.is_symlink():
            errors: list[FileSystemError] = []
            errors.append(
                FileSystemError(
                    str(unresolved_root.absolute()),
                    "symlink_root",
                    "Symbolic links are not followed",
                )
            )
            return FileScanResult([], errors, False)

        root = self._normalize_path(path)
        normalized_extensions = self._normalize_extensions(extensions)
        files: list[str] = []
        errors = []
        depth_limit = max_depth if max_depth is not None else (None if recursive else 0)

        if not root.exists():
            errors.append(
                FileSystemError(
                    str(root),
                    "not_found",
                    "The requested path does not exist",
                )
            )
            return FileScanResult([], errors, False)

        if not root.is_dir():
            errors.append(
                FileSystemError(
                    str(root),
                    "not_a_directory",
                    "The requested path is not a directory",
                )
            )
            return FileScanResult([], errors, False)

        self._scan_directory(root, 0, depth_limit, normalized_extensions, files, errors)
        files.sort(key=os.path.normcase)
        return FileScanResult(files, errors, not errors)

    def get_file_info(self, path: str | os.PathLike[str]) -> FileInfo:
        self._reject_symbolic_link(path)
        normalized_path = self._normalize_path(path)
        stat_result = normalized_path.stat()
        if not normalized_path.is_file():
            raise IsADirectoryError(str(normalized_path))
        return FileInfo(
            path=str(normalized_path),
            extension=normalized_path.suffix.lower(),
            size=stat_result.st_size,
            mtime=stat_result.st_mtime,
        )

    def calculate_hash(self, path: str | os.PathLike[str]) -> str:
        self._reject_symbolic_link(path)
        normalized_path = self._normalize_path(path)
        digest = hashlib.sha256()
        with normalized_path.open("rb") as file:
            for block in iter(lambda: file.read(self.HASH_BLOCK_SIZE), b""):
                digest.update(block)
        return digest.hexdigest()

    @staticmethod
    def normalize_path(path: str | os.PathLike[str]) -> Path:
        if not isinstance(path, (str, os.PathLike)):
            raise TypeError("path must be a filesystem path")
        return Path(path).expanduser().resolve()

    def exists(self, path: str | os.PathLike[str]) -> bool:
        unresolved_path = Path(path).expanduser()
        if not unresolved_path.is_absolute():
            unresolved_path = Path.cwd() / unresolved_path
        if unresolved_path.is_symlink():
            return False
        normalized_path = self._normalize_path(path)
        return normalized_path.exists()

    @contextmanager
    def model_write_lock(self, model: str) -> Iterator[None]:
        storage_path = self._get_model_storage_path(model)
        lock_path = storage_path / "sync.lock"
        thread_lock = self._get_thread_lock(lock_path)
        if not thread_lock.acquire(blocking=False):
            raise RuntimeError(f"Synchronization for model '{model}' is already running")

        lock_file = lock_path.open("a+b")
        acquired = False
        try:
            lock_file.seek(0, os.SEEK_END)
            if lock_file.tell() == 0:
                lock_file.write(b"\0")
                lock_file.flush()
            lock_file.seek(0)
            try:
                if os.name == "nt":
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as error:
                raise RuntimeError(
                    f"Synchronization for model '{model}' is already running"
                ) from error
            acquired = True
            yield
        finally:
            if acquired:
                lock_file.seek(0)
                if os.name == "nt":
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            lock_file.close()
            thread_lock.release()

    def read_sync_journal(self, model: str) -> dict[str, Any] | None:
        journal_path = self._get_sync_journal_path(model)
        try:
            raw = journal_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise RuntimeError("Synchronization journal must contain a JSON object")
        return value

    def write_sync_journal(
        self,
        model: str,
        journal: Mapping[str, Any],
    ) -> None:
        journal_path = self._get_sync_journal_path(model)
        temporary_path = journal_path.with_name(
            f".{journal_path.name}.{uuid4().hex}.tmp"
        )
        payload = json.dumps(
            dict(journal),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        try:
            with temporary_path.open("w", encoding="utf-8") as temporary_file:
                temporary_file.write(payload)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_path, journal_path)
        finally:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass

    def delete_sync_journal(self, model: str) -> None:
        try:
            self._get_sync_journal_path(model).unlink()
        except FileNotFoundError:
            pass

    def _scan_directory(
        self,
        directory: Path,
        current_depth: int,
        depth_limit: int | None,
        extensions: frozenset[str],
        files: list[str],
        errors: list[FileSystemError],
    ) -> None:
        if self._is_excluded(directory):
            return

        try:
            entries = sorted(
                os.scandir(directory),
                key=lambda entry: os.path.normcase(entry.name),
            )
        except OSError as error:
            errors.append(
                FileSystemError(str(directory), type(error).__name__, str(error))
            )
            return

        for entry in entries:
            entry_path = self._normalize_path(entry.path)
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if depth_limit is None or current_depth < depth_limit:
                        self._scan_directory(
                            entry_path,
                            current_depth + 1,
                            depth_limit,
                            extensions,
                            files,
                            errors,
                        )
                    continue
                if (
                    entry.is_file(follow_symlinks=False)
                    and entry_path.suffix.lower() in extensions
                    and not self._is_excluded(entry_path)
                ):
                    files.append(str(entry_path))
            except OSError as error:
                errors.append(
                    FileSystemError(
                        str(entry_path),
                        type(error).__name__,
                        str(error),
                    )
                )

    def _normalize_extensions(
        self,
        extensions: str | Iterable[str] | None,
    ) -> frozenset[str]:
        if extensions is None:
            values = self._config.get_supported_extensions()
        elif isinstance(extensions, str):
            values = extensions.split(",")
        else:
            values = extensions

        normalized = {
            extension.strip().lower()
            if extension.strip().startswith(".")
            else f".{extension.strip().lower()}"
            for extension in values
            if extension.strip()
        }
        return frozenset(normalized)

    def _get_model_storage_path(self, model: str) -> Path:
        if not isinstance(model, str) or not model.strip():
            raise ValueError("model must not be empty")
        storage_path = self._config.get_storage_path(model.strip())
        storage_path.mkdir(parents=True, exist_ok=True)
        return storage_path

    def _get_sync_journal_path(self, model: str) -> Path:
        return self._get_model_storage_path(model) / "sync-journal.json"

    @classmethod
    def _get_thread_lock(cls, lock_path: Path) -> threading.Lock:
        key = os.path.normcase(str(lock_path.resolve()))
        with cls._thread_locks_guard:
            return cls._thread_locks.setdefault(key, threading.Lock())

    def _is_excluded(self, path: Path) -> bool:
        normalized_path = self._normalize_path(path)
        try:
            normalized_path.relative_to(self._storage_path)
        except ValueError:
            return False
        return True

    @staticmethod
    def _normalize_path(path: str | os.PathLike[str]) -> Path:
        return FileSystem.normalize_path(path)

    @staticmethod
    def _reject_symbolic_link(path: str | os.PathLike[str]) -> None:
        unresolved_path = Path(path).expanduser()
        if not unresolved_path.is_absolute():
            unresolved_path = Path.cwd() / unresolved_path
        if unresolved_path.is_symlink():
            raise OSError("Symbolic links are not followed")
