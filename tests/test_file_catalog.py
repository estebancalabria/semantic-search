from datetime import datetime, timezone
from pathlib import Path

from config import Config
from catalog.tracked_files import FileCatalog
from models.file_model import FileModel


def _model(tmp_path: Path, status: str, reason: str | None) -> FileModel:
    path = (tmp_path / "documents" / "file.txt").resolve()
    is_ok = status == "ok"
    return FileModel(
        path=str(path),
        dir=str(path.parent),
        ext=".txt",
        size=25,
        mtime=100.5,
        hash="b" * 64 if is_ok else None,
        chunk_count=3 if is_ok else 0,
        status=status,
        reason=reason,
        detail=None if is_ok else "diagnostic",
        indexed_at=datetime.now(timezone.utc).isoformat(),
    )


def test_file_catalog_persists_all_states_and_updates(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    catalog = FileCatalog("model", config)

    indexed = _model(tmp_path, "ok", None)
    catalog.save_indexed(indexed)
    catalog.update_modification_data(indexed.path, 30, 101.5)

    stored = catalog.find_by_path(indexed.path)
    assert stored is not None
    assert stored == indexed.__class__(**{**indexed.__dict__, "size": 30, "mtime": 101.5})
    assert stored.hash == indexed.hash

    skipped = _model(tmp_path, "skipped", "no_text")
    catalog.save_skipped(skipped)
    failed = _model(tmp_path, "error", "locked")
    catalog.save_error(failed)

    assert catalog.find_by_path(indexed.path).status == "error"
    catalog.delete_by_path(indexed.path)
    assert catalog.find_by_path(indexed.path) is None
    catalog.close()


def test_file_catalog_persists_after_reopening(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    first = FileCatalog("model", config)
    file = _model(tmp_path, "ok", None)
    first.save_indexed(file)
    first.close()

    second = FileCatalog("model", config)
    assert second.find_by_path(file.path) == file
    second.close()


def test_file_catalog_delete_all_is_scoped_to_model(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    first = FileCatalog("model-a", config)
    second = FileCatalog("model-b", config)
    file = _model(tmp_path, "ok", None)
    first.save_indexed(file)
    second.save_indexed(file)

    first.delete_all()

    assert first.find_by_path(file.path) is None
    assert second.find_by_path(file.path) == file
    first.close()
    second.close()


def test_file_catalog_lists_all_registered_files(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    catalog = FileCatalog("model", config)
    paths = [
        (tmp_path / "B" / "file.txt").resolve(),
        (tmp_path / "A" / "file.txt").resolve(),
    ]
    for index, path in enumerate(paths):
        catalog.save_indexed(
            FileModel(
                path=str(path),
                dir=str(path.parent),
                ext=".txt",
                size=index + 1,
                mtime=float(index),
                hash=("b" if index == 0 else "a") * 64,
                chunk_count=1,
                status="ok",
                reason=None,
                detail=None,
                indexed_at=datetime.now(timezone.utc).isoformat(),
            )
        )

    listed = catalog.list_all()

    assert [file.path for file in listed] == sorted(
        [str(path) for path in paths],
    )
    catalog.close()
