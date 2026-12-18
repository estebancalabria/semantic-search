from datetime import datetime, timezone
from pathlib import Path

from catalog.scanned_files import ScanRegistry
from catalog.tracked_files import FileCatalog
from config import Config
from models.file_model import FileModel


def _save_file(catalog: FileCatalog, path: Path) -> None:
    resolved = path.resolve()
    catalog.save_indexed(
        FileModel(
            path=str(resolved),
            dir=str(resolved.parent),
            ext=resolved.suffix,
            size=10,
            mtime=1.0,
            hash="a" * 64,
            chunk_count=1,
            status="ok",
            reason=None,
            detail=None,
            indexed_at=datetime.now(timezone.utc).isoformat(),
        )
    )


def test_scan_registry_preserves_seen_and_respects_scope(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    root = (tmp_path / "documents").resolve()
    similar_prefix = (tmp_path / "documents-old").resolve()
    paths = [
        root / "root.txt",
        root / "nested" / "deep.txt",
        root / "nested" / "ignored.pdf",
        similar_prefix / "outside.txt",
    ]
    catalog = FileCatalog("model", config)
    for path in paths:
        _save_file(catalog, path)
    registry = ScanRegistry("model", config)

    registry.start_scan()
    registry.mark_as_scanned([str(paths[0])])
    deleted = registry.find_deleted_files(str(root), 1, [".txt"])

    assert deleted == [str(paths[1])]
    assert registry.find_deleted_files(str(root), 0, ["txt"]) == []
    assert registry.find_deleted_files(str(root), 1, ["pdf"]) == [str(paths[2])]
    assert str(paths[3]) not in deleted
    catalog.close()
    registry.close()


def test_start_scan_clears_previous_seen_registry(tmp_path: Path) -> None:
    config = Config(storage_path=tmp_path / "storage")
    root = tmp_path.resolve()
    path = root / "file.txt"
    catalog = FileCatalog("model", config)
    _save_file(catalog, path)
    registry = ScanRegistry("model", config)

    registry.start_scan()
    registry.mark_as_scanned([str(path)])
    assert registry.find_deleted_files(str(root), 0) == []

    registry.start_scan()
    assert registry.find_deleted_files(str(root), 0) == [str(path)]
    catalog.close()
    registry.close()
