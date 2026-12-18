import pytest

from catalog._database_connection import DatabaseConnection
from catalog.sync_runs import SyncHistory
from config import Config


def test_sync_history_records_start_and_finish(tmp_path) -> None:
    config = Config(storage_path=tmp_path)
    history = SyncHistory("model", config)

    run_id = history.start()
    history.finish(
        run_id,
        {
            "files_scanned": 5,
            "files_indexed": 3,
            "files_deleted": 1,
            "files_failed": 2,
        },
    )
    history.close()

    database = DatabaseConnection("model", config)
    row = database.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()

    assert row["finished_at"] is not None
    assert row["files_scanned"] == 5
    assert row["files_indexed"] == 3
    assert row["files_deleted"] == 1
    assert row["files_failed"] == 2
    assert row["finished_at"] >= row["started_at"]
    assert row["started_at"].endswith("+00:00")
    database.close()


def test_sync_history_rejects_invalid_counters_and_missing_run(tmp_path) -> None:
    history = SyncHistory("model", Config(storage_path=tmp_path))

    with pytest.raises(ValueError):
        history.finish(
            999,
            {
                "files_scanned": 1,
                "files_indexed": 2,
                "files_deleted": 0,
                "files_failed": 0,
            },
        )
    with pytest.raises(LookupError):
        history.finish(
            999,
            {
                "files_scanned": 1,
                "files_indexed": 1,
                "files_deleted": 0,
                "files_failed": 0,
            },
        )
    history.close()
