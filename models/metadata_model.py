from dataclasses import dataclass
from datetime import datetime


@dataclass
class MetadataModel:
    model: str
    schema_version: int
    last_run_started_at: str | None
    chunk_size: int
    chunk_overlap: int

    def validate(self) -> None:
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model must not be empty")
        if (
            not isinstance(self.schema_version, int)
            or isinstance(self.schema_version, bool)
            or self.schema_version <= 0
        ):
            raise ValueError("schema_version must be a positive integer")
        if (
            not isinstance(self.chunk_size, int)
            or isinstance(self.chunk_size, bool)
            or self.chunk_size <= 0
        ):
            raise ValueError("chunk_size must be greater than zero")
        if (
            not isinstance(self.chunk_overlap, int)
            or isinstance(self.chunk_overlap, bool)
            or not 0 <= self.chunk_overlap < self.chunk_size
        ):
            raise ValueError(
                "chunk_overlap must be zero or greater and less than chunk_size"
            )
        if self.last_run_started_at is not None:
            if not isinstance(self.last_run_started_at, str):
                raise ValueError("last_run_started_at must be a string or None")
            try:
                parsed = datetime.fromisoformat(
                    self.last_run_started_at.replace("Z", "+00:00")
                )
            except ValueError as error:
                raise ValueError(
                    "last_run_started_at must be a valid ISO 8601 timestamp"
                ) from error
            if parsed.tzinfo is None or parsed.utcoffset().total_seconds() != 0:
                raise ValueError("last_run_started_at must be in UTC")

    def requires_reindex(
        self,
        model: str,
        chunk_size: int,
        chunk_overlap: int,
    ) -> bool:
        self.validate()
        return (
            self.model != model
            or self.chunk_size != chunk_size
            or self.chunk_overlap != chunk_overlap
        )

    def to_dict(self) -> dict[str, str]:
        self.validate()
        values = {
            "model": self.model,
            "schema_version": str(self.schema_version),
            "chunk_size": str(self.chunk_size),
            "chunk_overlap": str(self.chunk_overlap),
        }
        if self.last_run_started_at is not None:
            values["last_run_started_at"] = self.last_run_started_at
        return values
