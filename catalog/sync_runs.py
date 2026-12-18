from collections.abc import Mapping
from datetime import datetime, timezone

from config import Config

from catalog._database_connection import DatabaseConnection


class SyncHistory:
    def __init__(
        self,
        model: str,
        config: Config | None = None,
    ) -> None:
        self._database = DatabaseConnection(model, config)

    @classmethod
    def _from_database(cls, database: DatabaseConnection) -> "SyncHistory":
        instance = cls.__new__(cls)
        instance._database = database
        return instance

    def start(self) -> int:
        started_at = self._utc_now()
        with self._database.transaction():
            cursor = self._database.execute(
                "INSERT INTO runs (started_at) VALUES (?)",
                (started_at,),
            )
            run_id = cursor.lastrowid
        if run_id is None:
            raise RuntimeError("SQLite did not return a synchronization run ID")
        return int(run_id)

    def finish(self, run_id: int, counters: Mapping[str, int]) -> None:
        required = {
            "files_scanned",
            "files_indexed",
            "files_deleted",
            "files_failed",
        }
        if set(counters) != required:
            raise ValueError("counters must contain the four synchronization totals")
        values = {name: counters[name] for name in required}
        if any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
            for value in values.values()
        ):
            raise ValueError("synchronization counters must be non-negative integers")
        if values["files_indexed"] + values["files_failed"] > values["files_scanned"]:
            raise ValueError(
                "indexed and failed files cannot exceed scanned files"
            )

        with self._database.transaction():
            cursor = self._database.execute(
                """
                UPDATE runs
                SET finished_at = ?,
                    files_scanned = ?,
                    files_indexed = ?,
                    files_deleted = ?,
                    files_failed = ?
                WHERE id = ?
                """,
                (
                    self._utc_now(),
                    values["files_scanned"],
                    values["files_indexed"],
                    values["files_deleted"],
                    values["files_failed"],
                    run_id,
                ),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"synchronization run {run_id} does not exist")

    def close(self) -> None:
        self._database.close()

    @staticmethod
    def _utc_now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")
