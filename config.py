import hashlib
import os
import re
import sys
from pathlib import Path


class Config:
    DEFAULT_MODEL = "intfloat/multilingual-e5-small"
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 150
    MAX_FILE_SIZE = 100 * 1024 * 1024
    DEFAULT_TOP = 5
    SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".pptx", ".md", ".txt")

    def __init__(
        self,
        *,
        default_model: str = DEFAULT_MODEL,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP,
        max_file_size: int = MAX_FILE_SIZE,
        default_top: int = DEFAULT_TOP,
        storage_path: str | os.PathLike[str] | None = None,
    ) -> None:
        if not default_model.strip():
            raise ValueError("default_model must not be empty")
        if not isinstance(chunk_size, int) or chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if not isinstance(chunk_overlap, int) or not 0 <= chunk_overlap < chunk_size:
            raise ValueError("chunk_overlap must be zero or greater and less than chunk_size")
        if not isinstance(max_file_size, int) or max_file_size <= 0:
            raise ValueError("max_file_size must be greater than zero")
        if not isinstance(default_top, int) or default_top <= 0:
            raise ValueError("default_top must be greater than zero")

        self._default_model = default_model
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._max_file_size = max_file_size
        self._default_top = default_top
        self._storage_path = self._resolve_storage_path(storage_path)

    def get_default_model(self) -> str:
        return self._default_model

    def get_chunk_size(self) -> int:
        return self._chunk_size

    def get_chunk_overlap(self) -> int:
        return self._chunk_overlap

    def get_storage_path(self, model: str | None = None) -> Path:
        model_name = self._default_model if model is None else model.strip()
        if not model_name:
            raise ValueError("model must not be empty")

        readable_name = re.sub(r"[^A-Za-z0-9._-]+", "-", model_name)
        readable_name = readable_name.strip(".-_") or "model"
        digest = hashlib.sha256(model_name.encode("utf-8")).hexdigest()[:12]
        return self._storage_path / f"{readable_name}-{digest}"

    def get_catalog_path(self, model: str | None = None) -> Path:
        return self.get_storage_path(model) / "catalog.sqlite3"

    def get_vector_store_path(self, model: str | None = None) -> Path:
        return self.get_storage_path(model) / "chroma"

    def get_storage_base_path(self) -> Path:
        return self._storage_path

    def get_max_file_size(self) -> int:
        return self._max_file_size

    def get_default_top(self) -> int:
        return self._default_top

    def get_supported_extensions(self) -> tuple[str, ...]:
        return self.SUPPORTED_EXTENSIONS

    @staticmethod
    def _resolve_storage_path(
        storage_path: str | os.PathLike[str] | None,
    ) -> Path:
        if storage_path is not None:
            return Path(storage_path).expanduser().resolve()

        if sys.platform == "win32":
            local_app_data = os.environ.get("LOCALAPPDATA")
            base_path = (
                Path(local_app_data)
                if local_app_data
                else Path.home() / "AppData" / "Local"
            )
            return base_path / "semantic-search"

        if sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / "semantic-search"

        xdg_data_home = os.environ.get("XDG_DATA_HOME")
        base_path = (
            Path(xdg_data_home).expanduser()
            if xdg_data_home
            else Path.home() / ".local" / "share"
        )
        return base_path / "semantic-search"
