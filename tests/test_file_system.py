import hashlib
import os
from pathlib import Path

import pytest

import file_system
from config import Config
from file_system import FileSystem


def _write(path: Path, content: bytes = b"content") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def test_list_files_filters_extensions_and_root_depth(tmp_path: Path) -> None:
    root_file = _write(tmp_path / "documento.PDF")
    _write(tmp_path / "ignored.csv")
    _write(tmp_path / "nested" / "note.txt")
    file_system = FileSystem(Config(storage_path=tmp_path / "storage"))

    result = file_system.list_files(tmp_path, extensions=["pdf"])

    assert result.files == [str(root_file.resolve())]
    assert result.errors == []
    assert result.is_complete is True


def test_list_files_applies_recursive_and_max_depth(tmp_path: Path) -> None:
    root_file = _write(tmp_path / "root.txt")
    first_level = _write(tmp_path / "one" / "first.txt")
    _write(tmp_path / "one" / "two" / "second.txt")
    file_system = FileSystem(Config(storage_path=tmp_path / "storage"))

    recursive_result = file_system.list_files(tmp_path, recursive=True)
    depth_result = file_system.list_files(
        tmp_path,
        recursive=False,
        max_depth=1,
    )

    assert set(recursive_result.files) == {
        str(root_file.resolve()),
        str(first_level.resolve()),
        str((tmp_path / "one" / "two" / "second.txt").resolve()),
    }
    assert depth_result.files == sorted(
        [str(root_file.resolve()), str(first_level.resolve())],
        key=os.path.normcase,
    )


def test_relative_paths_resolve_from_current_working_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    expected = _write(tmp_path / "carpeta con espacios" / "español.txt")

    result = FileSystem(Config(storage_path=tmp_path / "storage")).list_files(
        "carpeta con espacios"
    )

    assert result.files == [str(expected.resolve())]


def test_normalize_path_is_available_as_public_api(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    assert FileSystem.normalize_path("./documento.txt") == (
        tmp_path / "documento.txt"
    ).resolve()


def test_file_info_and_hash_match_file_contents(tmp_path: Path) -> None:
    content = b"semantic search\x00binary"
    path = _write(tmp_path / "document.md", content)
    file_system = FileSystem(Config(storage_path=tmp_path / "storage"))

    info = file_system.get_file_info(path)

    assert info.path == str(path.resolve())
    assert info.extension == ".md"
    assert info.size == len(content)
    assert info.mtime > 0
    assert file_system.calculate_hash(path) == hashlib.sha256(content).hexdigest()


def test_list_files_excludes_persistent_storage(tmp_path: Path) -> None:
    storage = tmp_path / "storage"
    _write(storage / "internal.txt")
    visible = _write(tmp_path / "visible.txt")

    result = FileSystem(Config(storage_path=storage)).list_files(
        tmp_path,
        recursive=True,
    )

    assert result.files == [str(visible.resolve())]


def test_inaccessible_directory_marks_scan_incomplete(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    original_scandir = file_system.os.scandir

    def failing_scandir(path: str | os.PathLike[str]) -> object:
        if Path(path) == blocked:
            raise PermissionError("access denied")
        return original_scandir(path)

    monkeypatch.setattr(file_system.os, "scandir", failing_scandir)

    result = FileSystem(Config(storage_path=tmp_path / "storage")).list_files(
        tmp_path,
        recursive=True,
    )

    assert result.is_complete is False
    assert len(result.errors) == 1
    assert result.errors[0].path == str(blocked.resolve())
    assert result.errors[0].reason == "PermissionError"


def test_symbolic_links_are_not_followed(tmp_path: Path) -> None:
    target = _write(tmp_path / "target" / "file.txt")
    link = tmp_path / "link.txt"
    directory_link = tmp_path / "linked-directory"
    try:
        link.symlink_to(target)
        directory_link.symlink_to(target.parent, target_is_directory=True)
    except OSError as error:
        pytest.skip(f"Symbolic links are unavailable: {error}")

    file_system = FileSystem(Config(storage_path=tmp_path / "storage"))
    result = file_system.list_files(tmp_path, recursive=True)

    assert result.files == [str(target.resolve())]
    assert file_system.exists(link) is False
    with pytest.raises(OSError):
        file_system.get_file_info(link)


def test_list_files_rejects_negative_max_depth(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        FileSystem(Config(storage_path=tmp_path / "storage")).list_files(
            tmp_path,
            max_depth=-1,
        )


def test_sync_journal_is_atomic_and_persistent_between_instances(
    tmp_path: Path,
) -> None:
    config = Config(storage_path=tmp_path / "storage")
    first = FileSystem(config)
    journal = {
        "kind": "file_update",
        "model": "model",
        "path": str((tmp_path / "documento.txt").resolve()),
    }

    first.write_sync_journal("model", journal)

    second = FileSystem(config)
    assert second.read_sync_journal("model") == journal
    second.delete_sync_journal("model")
    assert first.read_sync_journal("model") is None
    assert list(
        config.get_storage_path("model").glob(".sync-journal.json.*.tmp")
    ) == []


def test_model_write_lock_is_exclusive_and_released(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    first = FileSystem(config)
    second = FileSystem(config)

    with first.model_write_lock("model"):
        with pytest.raises(RuntimeError, match="already running"):
            with second.model_write_lock("model"):
                pass
        with first.model_write_lock("other-model"):
            pass

    with second.model_write_lock("model"):
        pass
