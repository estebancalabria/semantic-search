import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass
class ChunkModel:
    id: str
    file_path: str
    text: str
    chunk_index: int
    page: int | None
    slide: int | None
    embedding: Sequence[float] | None = None
    section: str | None = None

    def validate(self) -> None:
        if not isinstance(self.id, str) or not self.id:
            raise ValueError("id must not be empty")
        if not isinstance(self.file_path, str) or not Path(self.file_path).is_absolute():
            raise ValueError("file_path must be an absolute path")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("text must not be empty")
        if (
            not isinstance(self.chunk_index, int)
            or isinstance(self.chunk_index, bool)
            or self.chunk_index < 0
        ):
            raise ValueError("chunk_index must be a non-negative integer")
        self._validate_optional_position("page", self.page)
        self._validate_optional_position("slide", self.slide)
        if self.section is not None and (
            not isinstance(self.section, str) or not self.section.strip()
        ):
            raise ValueError("section must be a non-empty string or None")
        if self.embedding is not None:
            if not self.embedding:
                raise ValueError("embedding must not be empty")
            if any(
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
                for value in self.embedding
            ):
                raise ValueError("embedding values must be finite numbers")

    def to_metadata(self) -> dict[str, str | int]:
        self.validate()
        metadata: dict[str, str | int] = {
            "file_path": self.file_path,
            "chunk_index": self.chunk_index,
        }
        if self.page is not None:
            metadata["page"] = self.page
        if self.slide is not None:
            metadata["slide"] = self.slide
        if self.section is not None:
            metadata["section"] = self.section
        return metadata

    def to_document(self) -> str:
        self.validate()
        return self.text

    @staticmethod
    def _validate_optional_position(name: str, value: int | None) -> None:
        if value is not None and (
            not isinstance(value, int) or isinstance(value, bool) or value <= 0
        ):
            raise ValueError(f"{name} must be a positive integer or None")
