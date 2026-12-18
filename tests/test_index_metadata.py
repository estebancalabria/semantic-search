import sqlite3

import pytest

from catalog.index_metadata import IndexMetadata
from config import Config


def test_index_metadata_updates_and_retrieves_values(tmp_path) -> None:
    config = Config(storage_path=tmp_path)
    metadata = IndexMetadata("model", config)

    metadata.set_value("model", "organization/model")
    metadata.set_value("chunk_size", 1000)
    metadata.set_value("chunk_overlap", 150)

    assert metadata.get_value("model") == "organization/model"
    assert metadata.get_value("chunk_size") == "1000"
    assert metadata.get_value("chunk_overlap") == "150"
    assert metadata.get_value("last_run_started_at") is None
    with pytest.raises(ValueError):
        metadata.get_value("unknown")
    with pytest.raises(sqlite3.IntegrityError):
        metadata.set_value("last_run_started_at", "not-a-date")
    metadata.close()


def test_metadata_is_isolated_by_model(tmp_path) -> None:
    config = Config(storage_path=tmp_path)
    first = IndexMetadata("first", config)
    second = IndexMetadata("second", config)

    first.set_value("model", "first")
    assert second.get_value("model") is None

    first.close()
    second.close()
