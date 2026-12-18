from config import Config
from models.file_model import FileModel

from catalog._database_connection import DatabaseConnection


class FileCatalog:
    def __init__(
        self,
        model: str,
        config: Config | None = None,
    ) -> None:
        self._database = DatabaseConnection(model, config)

    @classmethod
    def _from_database(cls, database: DatabaseConnection) -> "FileCatalog":
        instance = cls.__new__(cls)
        instance._database = database
        return instance

    def find_by_path(self, path: str) -> FileModel | None:
        row = self._database.execute(
            """
            SELECT path, dir, ext, size, mtime, hash, chunk_count,
                   status, reason, detail, indexed_at
            FROM files
            WHERE path = ?
            """,
            (path,),
        ).fetchone()
        if row is None:
            return None
        file = FileModel(**dict(row))
        file.validate()
        return file

    def list_all(self) -> list[FileModel]:
        rows = self._database.execute(
            """
            SELECT path, dir, ext, size, mtime, hash, chunk_count,
                   status, reason, detail, indexed_at
            FROM files
            ORDER BY path
            """
        ).fetchall()
        files = [FileModel(**dict(row)) for row in rows]
        for file in files:
            file.validate()
        return files

    def save_indexed(self, file: FileModel) -> None:
        self._save(file, "ok")

    def save_skipped(self, file: FileModel) -> None:
        self._save(file, "skipped")

    def save_error(self, file: FileModel) -> None:
        self._save(file, "error")

    def update_modification_data(
        self,
        path: str,
        size: int,
        mtime: float,
    ) -> None:
        if not FileModel._is_non_negative_int(size):
            raise ValueError("size must be a non-negative integer")
        if not FileModel._is_non_negative_number(mtime):
            raise ValueError("mtime must be a non-negative number")
        with self._database.transaction():
            self._database.execute(
                "UPDATE files SET size = ?, mtime = ? WHERE path = ?",
                (size, mtime, path),
            )

    def delete_by_path(self, path: str) -> None:
        with self._database.transaction():
            self._database.execute("DELETE FROM files WHERE path = ?", (path,))

    def delete_all(self) -> None:
        with self._database.transaction():
            self._database.execute("DELETE FROM files")

    def close(self) -> None:
        self._database.close()

    def _save(self, file: FileModel, expected_status: str) -> None:
        file.validate()
        if file.status != expected_status:
            raise ValueError(f"file status must be {expected_status}")
        with self._database.transaction():
            self._database.execute(
                """
                INSERT INTO files (
                    path, dir, ext, size, mtime, hash, chunk_count,
                    status, reason, detail, indexed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    dir = excluded.dir,
                    ext = excluded.ext,
                    size = excluded.size,
                    mtime = excluded.mtime,
                    hash = excluded.hash,
                    chunk_count = excluded.chunk_count,
                    status = excluded.status,
                    reason = excluded.reason,
                    detail = excluded.detail,
                    indexed_at = excluded.indexed_at
                """,
                (
                    file.path,
                    file.dir,
                    file.ext,
                    file.size,
                    file.mtime,
                    file.hash,
                    file.chunk_count,
                    file.status,
                    file.reason,
                    file.detail,
                    file.indexed_at,
                ),
            )
