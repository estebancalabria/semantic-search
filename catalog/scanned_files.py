from collections.abc import Iterable
from pathlib import Path

from config import Config

from catalog._database_connection import DatabaseConnection


class ScanRegistry:
    def __init__(
        self,
        model: str,
        config: Config | None = None,
    ) -> None:
        self._database = DatabaseConnection(model, config)

    @classmethod
    def _from_database(cls, database: DatabaseConnection) -> "ScanRegistry":
        instance = cls.__new__(cls)
        instance._database = database
        return instance

    def start_scan(self) -> None:
        with self._database.transaction():
            self._database.execute("DELETE FROM seen")

    def mark_as_scanned(self, paths: Iterable[str]) -> None:
        values = [(path,) for path in paths if path]
        if not values:
            return
        with self._database.transaction():
            self._database.executemany(
                "INSERT OR IGNORE INTO seen (path) VALUES (?)",
                values,
            )

    def find_deleted_files(
        self,
        folder: str,
        max_depth: int | None = None,
        extensions: Iterable[str] | str | None = None,
    ) -> list[str]:
        if max_depth is not None and (
            not isinstance(max_depth, int)
            or isinstance(max_depth, bool)
            or max_depth < 0
        ):
            raise ValueError("max_depth must be zero or greater")

        root = Path(folder).expanduser().resolve()
        normalized_extensions = self._normalize_extensions(extensions)
        candidates = self._database.execute(
            """
            SELECT files.path
            FROM files
            LEFT JOIN seen ON seen.path = files.path
            WHERE seen.path IS NULL
            ORDER BY files.path
            """
        ).fetchall()

        deleted = []
        for row in candidates:
            path = Path(row["path"])
            if normalized_extensions and path.suffix.lower() not in normalized_extensions:
                continue
            try:
                relative = path.resolve(strict=False).relative_to(root)
            except ValueError:
                continue
            relative_directory_depth = max(len(relative.parts) - 1, 0)
            if max_depth is None or relative_directory_depth <= max_depth:
                deleted.append(str(path))
        return deleted

    def close(self) -> None:
        self._database.close()

    @staticmethod
    def _normalize_extensions(
        extensions: Iterable[str] | str | None,
    ) -> frozenset[str]:
        if extensions is None:
            return frozenset()
        values = extensions.split(",") if isinstance(extensions, str) else extensions
        return frozenset(
            value.strip().lower()
            if value.strip().startswith(".")
            else f".{value.strip().lower()}"
            for value in values
            if value.strip()
        )
