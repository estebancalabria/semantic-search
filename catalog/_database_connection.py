import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from itertools import count
from pathlib import Path

from config import Config


class DatabaseConnection:
    DATABASE_NAME = "catalog.sqlite3"
    SCHEMA = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS files (
    path         TEXT    NOT NULL PRIMARY KEY
                         CHECK (length(path) > 0),
    dir          TEXT    NOT NULL
                         CHECK (length(dir) > 0),
    ext          TEXT    NOT NULL
                         CHECK (ext IN ('.pdf', '.docx', '.pptx', '.txt', '.md')),
    size         INTEGER NOT NULL
                         CHECK (size >= 0),
    mtime        REAL    NOT NULL
                         CHECK (mtime >= 0),
    hash         TEXT
                         CHECK (hash IS NULL
                                OR (length(hash) IN (64, 128)
                                    AND hash NOT GLOB '*[^0-9a-f]*')),
    chunk_count  INTEGER NOT NULL DEFAULT 0
                         CHECK (chunk_count >= 0),
    status       TEXT    NOT NULL
                         CHECK (status IN ('ok', 'skipped', 'error')),
    reason       TEXT
                         CHECK (reason IS NULL
                                OR reason IN ('no_text', 'empty', 'too_large', 'garbled',
                                              'encrypted', 'corrupt', 'locked', 'unexpected')),
    detail       TEXT,
    indexed_at   TEXT    NOT NULL
                         CHECK (datetime(indexed_at) IS NOT NULL
                                AND indexed_at GLOB '????-??-??T??:??:??*'),

    CHECK (
        (status = 'ok'      AND reason IS NULL)
     OR (status = 'skipped' AND reason IN ('no_text', 'empty', 'too_large', 'garbled'))
     OR (status = 'error'   AND reason IN ('encrypted', 'corrupt', 'locked', 'unexpected'))
    ),
    CHECK (
        (status = 'ok' AND chunk_count > 0 AND hash IS NOT NULL)
     OR (status <> 'ok' AND chunk_count = 0)
    ),
    CHECK (status <> 'ok' OR detail IS NULL),
    CHECK (substr(path, 1, length(dir)) = dir)
) STRICT;

CREATE INDEX IF NOT EXISTS idx_files_dir ON files (dir);
CREATE INDEX IF NOT EXISTS idx_files_status ON files (status, reason);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT NOT NULL PRIMARY KEY
                CHECK (key IN ('model', 'schema_version', 'last_run_started_at',
                               'chunk_size', 'chunk_overlap')),
    value TEXT NOT NULL
                CHECK (length(value) > 0),

    CHECK (key <> 'schema_version'
           OR (value NOT GLOB '*[^0-9]*')),
    CHECK (key <> 'last_run_started_at'
           OR (datetime(value) IS NOT NULL
               AND value GLOB '????-??-??T??:??:??*')),
    CHECK (key NOT IN ('chunk_size', 'chunk_overlap')
           OR (value NOT GLOB '*[^0-9]*' AND length(value) > 0)),
    CHECK (key <> 'chunk_size' OR CAST(value AS INTEGER) > 0),
    CHECK (key <> 'chunk_overlap' OR CAST(value AS INTEGER) >= 0)
) STRICT;

INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', '1');

CREATE TABLE IF NOT EXISTS runs (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at     TEXT    NOT NULL
                           CHECK (datetime(started_at) IS NOT NULL
                                  AND started_at GLOB '????-??-??T??:??:??*'),
    finished_at    TEXT
                           CHECK (finished_at IS NULL
                                  OR (datetime(finished_at) IS NOT NULL
                                      AND finished_at GLOB '????-??-??T??:??:??*'
                                      AND finished_at >= started_at)),
    files_scanned  INTEGER NOT NULL DEFAULT 0 CHECK (files_scanned >= 0),
    files_indexed  INTEGER NOT NULL DEFAULT 0 CHECK (files_indexed >= 0),
    files_deleted  INTEGER NOT NULL DEFAULT 0 CHECK (files_deleted >= 0),
    files_failed   INTEGER NOT NULL DEFAULT 0 CHECK (files_failed >= 0),

    CHECK (files_indexed + files_failed <= files_scanned)
) STRICT;

CREATE TEMP TABLE IF NOT EXISTS seen (
    path TEXT NOT NULL PRIMARY KEY
              CHECK (length(path) > 0)
) STRICT;
"""

    def __init__(
        self,
        model: str,
        config: Config | None = None,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise ValueError("model must not be empty")
        if sqlite3.sqlite_version_info < (3, 37, 0):
            raise RuntimeError(
                "SQLite 3.37 or newer is required for STRICT tables"
            )

        configuration = config or Config()
        storage_path = configuration.get_storage_path(model)
        storage_path.mkdir(parents=True, exist_ok=True)
        self._database_path = configuration.get_catalog_path(model)
        self._connection = sqlite3.connect(self._database_path)
        self._connection.row_factory = sqlite3.Row
        self._savepoint_ids = count()
        self._initialize()

    @property
    def database_path(self) -> Path:
        return self._database_path

    def execute(
        self,
        statement: str,
        parameters: object = (),
    ) -> sqlite3.Cursor:
        return self._connection.execute(statement, parameters)

    def executemany(
        self,
        statement: str,
        parameters: list[tuple[str]] | list[tuple[object, ...]],
    ) -> sqlite3.Cursor:
        return self._connection.executemany(statement, parameters)

    @contextmanager
    def transaction(self) -> Iterator[None]:
        if self._connection.in_transaction:
            savepoint = f"catalog_savepoint_{next(self._savepoint_ids)}"
            self.execute(f"SAVEPOINT {savepoint}")
            try:
                yield
                self.execute(f"RELEASE SAVEPOINT {savepoint}")
            except Exception:
                self.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                self.execute(f"RELEASE SAVEPOINT {savepoint}")
                raise
            return

        try:
            self.execute("BEGIN")
            yield
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise

    def close(self) -> None:
        self._connection.close()

    def _initialize(self) -> None:
        try:
            self._connection.executescript(self.SCHEMA)
            journal_mode = self.execute("PRAGMA journal_mode").fetchone()
            if journal_mode is None or str(journal_mode[0]).lower() != "wal":
                raise RuntimeError("SQLite could not enable WAL journal mode")
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            self._connection.close()
            raise
