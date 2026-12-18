from config import Config

from catalog._database_connection import DatabaseConnection


class IndexMetadata:
    ALLOWED_KEYS = frozenset(
        {
            "model",
            "schema_version",
            "last_run_started_at",
            "chunk_size",
            "chunk_overlap",
        }
    )

    def __init__(
        self,
        model: str,
        config: Config | None = None,
    ) -> None:
        self._database = DatabaseConnection(model, config)

    @classmethod
    def _from_database(cls, database: DatabaseConnection) -> "IndexMetadata":
        instance = cls.__new__(cls)
        instance._database = database
        return instance

    def get_value(self, key: str) -> str | None:
        self._validate_key(key)
        row = self._database.execute(
            "SELECT value FROM meta WHERE key = ?",
            (key,),
        ).fetchone()
        return None if row is None else str(row["value"])

    def set_value(self, key: str, value: object) -> None:
        self._validate_key(key)
        stored_value = str(value)
        if not stored_value:
            raise ValueError("value must not be empty")
        with self._database.transaction():
            self._database.execute(
                """
                INSERT INTO meta (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, stored_value),
            )

    def close(self) -> None:
        self._database.close()

    @classmethod
    def _validate_key(cls, key: str) -> None:
        if key not in cls.ALLOWED_KEYS:
            raise ValueError(f"unsupported metadata key: {key}")
