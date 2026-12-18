import sqlite3

import pytest

from catalog._database_connection import DatabaseConnection
from catalog.scanned_files import ScanRegistry
from catalog.tracked_files import FileCatalog
from config import Config


def test_database_connection_creates_schema_and_rolls_back(tmp_path) -> None:
    database = DatabaseConnection("organization/model", Config(storage_path=tmp_path))

    tables = {
        row["name"]
        for row in database.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    temp_tables = {
        row["name"]
        for row in database.execute(
            "SELECT name FROM sqlite_temp_master WHERE type = 'table'"
        ).fetchall()
    }
    schema_sql = database.execute(
        "SELECT sql FROM sqlite_master WHERE name = 'files'"
    ).fetchone()["sql"]

    assert database.database_path.name == "catalog.sqlite3"
    assert {"files", "meta", "runs"} <= tables
    assert "seen" in temp_tables
    assert "STRICT" in schema_sql
    assert database.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()[0] == "1"
    assert database.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"

    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction():
            database.execute(
                "INSERT INTO meta (key, value) VALUES ('model', 'first')"
            )
            database.execute(
                "INSERT INTO meta (key, value) VALUES ('invalid', 'value')"
            )

    assert database.execute("SELECT value FROM meta WHERE key = 'model'").fetchone() is None
    database.close()


def test_database_reopens_with_persistent_tables_without_seen(tmp_path) -> None:
    config = Config(storage_path=tmp_path)
    first = DatabaseConnection("model", config)
    first.execute("INSERT INTO seen (path) VALUES (?)", ("temporary",))
    first.close()

    second = DatabaseConnection("model", config)

    assert second.execute("SELECT COUNT(*) FROM seen").fetchone()[0] == 0
    assert second.execute("SELECT COUNT(*) FROM meta").fetchone()[0] >= 1
    second.close()


def test_components_can_share_connection_and_nested_transaction(tmp_path) -> None:
    database = DatabaseConnection("model", Config(storage_path=tmp_path))
    catalog = FileCatalog._from_database(database)
    registry = ScanRegistry._from_database(database)

    with pytest.raises(sqlite3.IntegrityError):
        with database.transaction():
            database.execute(
                "INSERT INTO meta (key, value) VALUES ('model', 'shared')"
            )
            registry.mark_as_scanned(["temporary"])
            database.execute(
                "INSERT INTO meta (key, value) VALUES ('invalid', 'value')"
            )

    assert database.execute("SELECT value FROM meta WHERE key = 'model'").fetchone() is None
    assert database.execute("SELECT COUNT(*) FROM seen").fetchone()[0] == 0

    registry.mark_as_scanned(["kept"])
    assert database.execute("SELECT path FROM seen").fetchone()["path"] == "kept"
    catalog.close()
