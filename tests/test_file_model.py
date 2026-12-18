from datetime import datetime, timezone
from pathlib import Path

import pytest

from models.file_model import FileModel


def _file_model(tmp_path: Path, **overrides: object) -> FileModel:
    path = (tmp_path / "document.pdf").resolve()
    values = {
        "path": str(path),
        "dir": str(path.parent),
        "ext": ".pdf",
        "size": 100,
        "mtime": 1234.5,
        "hash": "a" * 64,
        "chunk_count": 2,
        "status": "ok",
        "reason": None,
        "detail": None,
        "indexed_at": datetime.now(timezone.utc).isoformat(),
    }
    values.update(overrides)
    return FileModel(**values)


def test_file_model_validates_indexed_file_and_comparisons(tmp_path: Path) -> None:
    file = _file_model(tmp_path)

    file.validate()

    assert file.is_modified(100, 1234.5) is False
    assert file.is_modified(101, 1234.5) is True
    assert file.has_same_content("a" * 64) is True
    assert file.needs_retry() is False


@pytest.mark.parametrize("status,reason", [("skipped", "empty"), ("error", "locked")])
def test_file_model_accepts_non_indexed_states(
    tmp_path: Path,
    status: str,
    reason: str,
) -> None:
    file = _file_model(
        tmp_path,
        hash=None,
        chunk_count=0,
        status=status,
        reason=reason,
        detail="diagnostic",
    )

    file.validate()

    assert file.needs_retry() is (status == "error" and reason == "locked")


@pytest.mark.parametrize(
    "overrides",
    [
        {"ext": ".csv"},
        {"hash": "g" * 64},
        {"chunk_count": 0},
        {"status": "skipped", "chunk_count": 0, "hash": None, "reason": "corrupt"},
        {"status": "error", "chunk_count": 0, "hash": None, "reason": "empty"},
        {"indexed_at": "2026-01-01T00:00:00"},
    ],
)
def test_file_model_rejects_invalid_contracts(
    tmp_path: Path,
    overrides: dict[str, object],
) -> None:
    with pytest.raises(ValueError):
        _file_model(tmp_path, **overrides).validate()
