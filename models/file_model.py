import math
import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class FileModel:
    path: str
    dir: str
    ext: str
    size: int
    mtime: float
    hash: str | None
    chunk_count: int
    status: str
    reason: str | None
    detail: str | None
    indexed_at: str

    SUPPORTED_EXTENSIONS = frozenset({".pdf", ".docx", ".pptx", ".txt", ".md"})
    STATUSES = frozenset({"ok", "skipped", "error"})
    SKIPPED_REASONS = frozenset({"no_text", "empty", "too_large", "garbled"})
    ERROR_REASONS = frozenset(
        {"encrypted", "corrupt", "locked", "unexpected"}
    )
    HASH_PATTERN = re.compile(r"^[0-9a-f]+$")

    def is_modified(self, size: int, mtime: float) -> bool:
        return self.size != size or self.mtime != mtime

    def has_same_content(self, hash: str) -> bool:
        return self.hash == hash

    def needs_retry(self) -> bool:
        return self.status == "error" and self.reason == "locked"

    def validate(self) -> None:
        if not isinstance(self.path, str) or not self.path:
            raise ValueError("path must not be empty")
        if not isinstance(self.dir, str) or not self.dir:
            raise ValueError("dir must not be empty")

        path = Path(self.path)
        directory = Path(self.dir)
        if not path.is_absolute() or not directory.is_absolute():
            raise ValueError("path and dir must be absolute")
        if os.path.normcase(os.path.normpath(str(path))) != os.path.normcase(
            self.path
        ):
            raise ValueError("path must be normalized")
        if os.path.normcase(os.path.normpath(str(directory))) != os.path.normcase(
            self.dir
        ):
            raise ValueError("dir must be normalized")
        if path.parent != directory:
            raise ValueError("dir must be the containing directory of path")
        if self.ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError("unsupported file extension")
        if path.suffix.lower() != self.ext:
            raise ValueError("ext must match the file path")
        if not self._is_non_negative_int(self.size):
            raise ValueError("size must be a non-negative integer")
        if not self._is_non_negative_number(self.mtime):
            raise ValueError("mtime must be a non-negative number")
        if self.hash is not None and not self._is_valid_hash(self.hash):
            raise ValueError("hash must be a lowercase hexadecimal hash")
        if not self._is_non_negative_int(self.chunk_count):
            raise ValueError("chunk_count must be a non-negative integer")
        if self.status not in self.STATUSES:
            raise ValueError("invalid status")
        if self.detail is not None and not isinstance(self.detail, str):
            raise ValueError("detail must be a string or None")
        self._validate_timestamp()
        self._validate_state()

    def _validate_state(self) -> None:
        if self.status == "ok":
            if self.reason is not None or self.detail is not None:
                raise ValueError("an indexed file cannot have a reason or detail")
            if self.hash is None or self.chunk_count <= 0:
                raise ValueError("an indexed file requires a hash and chunks")
            return

        if self.chunk_count != 0:
            raise ValueError("skipped or error files cannot have chunks")
        valid_reasons = (
            self.SKIPPED_REASONS
            if self.status == "skipped"
            else self.ERROR_REASONS
        )
        if self.reason not in valid_reasons:
            raise ValueError(f"invalid reason for status {self.status}")

    def _validate_timestamp(self) -> None:
        if not isinstance(self.indexed_at, str):
            raise ValueError("indexed_at must be an ISO 8601 string")
        try:
            parsed = datetime.fromisoformat(self.indexed_at.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("indexed_at must be a valid ISO 8601 timestamp") from error
        if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0:
            raise ValueError("indexed_at must be in UTC")

    @classmethod
    def _is_valid_hash(cls, value: str) -> bool:
        return (
            isinstance(value, str)
            and len(value) in (64, 128)
            and cls.HASH_PATTERN.fullmatch(value) is not None
        )

    @staticmethod
    def _is_non_negative_int(value: object) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0

    @staticmethod
    def _is_non_negative_number(value: object) -> bool:
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0
        )
