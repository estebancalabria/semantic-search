import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import chromadb

from config import Config
from models.chunk_model import ChunkModel


class VectorStore:
    _COLLECTION_NAME = "chunks"
    _WRITE_BATCH_SIZE = 1_000

    def __init__(
        self,
        model: str,
        config: Config | None = None,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise ValueError("model must be a non-empty string")

        self.model = model.strip()
        self._config = config or Config()
        storage_path = self._config.get_vector_store_path(self.model)
        storage_path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(storage_path))
        self._collection = self._create_collection()

    def add_chunks(self, chunks: Sequence[ChunkModel]) -> None:
        if isinstance(chunks, (str, bytes)) or not isinstance(chunks, Sequence):
            raise TypeError("chunks must be a sequence")

        prepared = [self._prepare_chunk(chunk) for chunk in chunks]
        if not prepared:
            return
        dimensions = {len(chunk["embedding"]) for chunk in prepared}
        if len(dimensions) != 1:
            raise ValueError("All chunks must have embeddings with the same dimension")
        if len({chunk["id"] for chunk in prepared}) != len(prepared):
            raise ValueError("Chunk IDs must be unique within a batch")

        for start in range(0, len(prepared), self._WRITE_BATCH_SIZE):
            batch = prepared[start : start + self._WRITE_BATCH_SIZE]
            self._collection.upsert(
                ids=[chunk["id"] for chunk in batch],
                documents=[chunk["document"] for chunk in batch],
                embeddings=[chunk["embedding"] for chunk in batch],
                metadatas=[chunk["metadata"] for chunk in batch],
            )

    def delete_by_file(self, path: str) -> None:
        normalized_path = self._normalize_path(path)
        self._collection.delete(where={"file_path": normalized_path})

    def search(
        self,
        embedding: Sequence[float],
        top: int,
        filters: Mapping[str, str | Sequence[str]] | None,
    ) -> list[tuple[ChunkModel, float]]:
        if not isinstance(top, int) or isinstance(top, bool) or top <= 0:
            raise ValueError("top must be a positive integer")
        vector = self._validate_embedding(embedding, "search embedding")
        where = self._build_where(filters)

        results = self._collection.query(
            query_embeddings=[vector],
            n_results=top,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        ids = self._first_result_list(results.get("ids"))
        documents = self._first_result_list(results.get("documents"))
        metadatas = self._first_result_list(results.get("metadatas"))
        distances = self._first_result_list(results.get("distances"))
        if not (len(ids) == len(documents) == len(metadatas) == len(distances)):
            raise RuntimeError("Vector store returned inconsistent search results")

        ranked = []
        for identifier, document, metadata, distance in zip(
            ids, documents, metadatas, distances
        ):
            score = self._distance_to_score(distance)
            chunk = self._to_chunk(identifier, document, metadata)
            ranked.append((chunk, score))
        ranked.sort(key=lambda result: result[1], reverse=True)
        return ranked

    def count_by_file(self, path: str) -> int:
        normalized_path = self._normalize_path(path)
        result = self._collection.get(
            where={"file_path": normalized_path},
            include=[],
        )
        return len(result.get("ids", []))

    def retrieval_diagnostics(
        self,
        filters: Mapping[str, str | Sequence[str]] | None,
        returned_ids: Sequence[str],
    ) -> dict[str, object]:
        where = self._build_where(filters)
        stored = self._collection.get(
            where=where,
            include=["metadatas"],
        )
        stored_ids = list(stored.get("ids", []))
        returned = list(dict.fromkeys(returned_ids))
        stored_id_set = set(stored_ids)
        returned_id_set = set(returned)
        stored_by_file = self._counts_by_file(stored.get("metadatas", []))
        missing_ids = sorted(stored_id_set - returned_id_set)
        unexpected_ids = sorted(returned_id_set - stored_id_set)
        return {
            "filtered_chunk_count": len(stored_ids),
            "unique_returned_count": len(returned),
            "duplicate_returned_count": len(returned_ids) - len(returned),
            "stored_by_file": stored_by_file,
            "missing_count": len(missing_ids),
            "missing_ids": missing_ids[:20],
            "missing_ids_omitted": max(0, len(missing_ids) - 20),
            "unexpected_ids": unexpected_ids[:20],
            "unexpected_ids_omitted": max(0, len(unexpected_ids) - 20),
        }

    def clear(self) -> None:
        self._client.delete_collection(self._COLLECTION_NAME)
        self._collection = self._create_collection()

    def _create_collection(self) -> Any:
        collection = self._client.get_or_create_collection(
            name=self._COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,
        )
        if collection.metadata is None or collection.metadata.get(
            "hnsw:space"
        ) != "cosine":
            raise ValueError("Existing vector collection is not configured for cosine distance")
        return collection

    def _prepare_chunk(self, chunk: ChunkModel) -> dict[str, Any]:
        if not isinstance(chunk, ChunkModel):
            raise TypeError("chunks must contain ChunkModel instances")
        chunk.validate()
        if chunk.embedding is None:
            raise ValueError(f"Chunk '{chunk.id}' does not have an embedding")

        file_path = self._normalize_path(chunk.file_path)
        embedding = self._validate_embedding(
            chunk.embedding, f"embedding for chunk '{chunk.id}'"
        )
        extension = Path(file_path).suffix.lower()
        if extension not in self._config.get_supported_extensions():
            raise ValueError(f"Chunk '{chunk.id}' has unsupported file format")
        metadata = {
            "file_path": file_path,
            "chunk_index": chunk.chunk_index,
            "format": extension.lstrip("."),
        }
        if not metadata["format"]:
            raise ValueError(f"Chunk '{chunk.id}' has no supported file format")
        if chunk.page is not None:
            metadata["page"] = chunk.page
        if chunk.slide is not None:
            metadata["slide"] = chunk.slide
        if chunk.section is not None:
            metadata["section"] = chunk.section
        return {
            "id": chunk.id,
            "document": chunk.to_document(),
            "embedding": embedding,
            "metadata": metadata,
        }

    def _build_where(
        self,
        filters: Mapping[str, str | Sequence[str]] | None,
    ) -> dict[str, Any] | None:
        if filters is None:
            return None
        if not isinstance(filters, Mapping):
            raise TypeError("filters must be a mapping")

        allowed = {"file_path", "file_paths", "format", "extension"}
        unknown = set(filters) - allowed
        if unknown:
            raise ValueError(f"Unknown search filter(s): {sorted(unknown)}")

        conditions = []
        for key, value in filters.items():
            if key == "file_path":
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        "Search filter 'file_path' must be a non-empty string"
                    )
                conditions.append({"file_path": self._normalize_path(value)})
            elif key == "file_paths":
                if (
                    isinstance(value, (str, bytes))
                    or not isinstance(value, Sequence)
                    or not value
                ):
                    raise ValueError(
                        "Search filter 'file_paths' must be a non-empty sequence"
                    )
                normalized_paths = []
                for path in value:
                    if not isinstance(path, str) or not path.strip():
                        raise ValueError(
                            "Search filter 'file_paths' must contain paths"
                        )
                    normalized_paths.append(self._normalize_path(path))
                conditions.append(
                    {"file_path": {"$in": list(dict.fromkeys(normalized_paths))}}
                )
            else:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"Search filter '{key}' must be a non-empty string"
                    )
                extension = value.strip().lower()
                if extension.startswith("."):
                    extension = extension[1:]
                if not extension:
                    raise ValueError("Search format filter must not be empty")
                if f".{extension}" not in self._config.get_supported_extensions():
                    raise ValueError(
                        f"Search filter 'format' does not support '.{extension}'"
                    )
                conditions.append({"format": extension})

        if not conditions:
            return None
        if len(conditions) == 1:
            return conditions[0]
        return {"$and": conditions}

    def _to_chunk(
        self,
        identifier: Any,
        document: Any,
        metadata: Any,
    ) -> ChunkModel:
        if not isinstance(identifier, str) or not isinstance(document, str):
            raise RuntimeError("Vector store returned an invalid chunk identity")
        if not isinstance(metadata, Mapping):
            raise RuntimeError("Vector store returned invalid chunk metadata")
        required = ("file_path", "chunk_index")
        if any(key not in metadata for key in required):
            raise RuntimeError("Vector store returned incomplete chunk metadata")

        chunk = ChunkModel(
            id=identifier,
            file_path=str(metadata["file_path"]),
            text=document,
            chunk_index=int(metadata["chunk_index"]),
            page=self._optional_int(metadata, "page"),
            slide=self._optional_int(metadata, "slide"),
            embedding=None,
            section=self._optional_string(metadata, "section"),
        )
        chunk.validate()
        return chunk

    @staticmethod
    def _distance_to_score(distance: object) -> float:
        if not isinstance(distance, (int, float)) or isinstance(distance, bool):
            raise RuntimeError("Vector store returned an invalid distance")
        numeric_distance = float(distance)
        if not math.isfinite(numeric_distance):
            raise RuntimeError("Vector store returned a non-finite distance")
        return min(1.0, max(0.0, 1.0 - numeric_distance))

    @staticmethod
    def _validate_embedding(
        embedding: Sequence[float],
        description: str,
    ) -> list[float]:
        if (
            isinstance(embedding, (str, bytes))
            or not isinstance(embedding, Sequence)
            or not embedding
        ):
            raise ValueError(f"{description} must be a non-empty sequence")
        values = []
        for value in embedding:
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"{description} must contain only numbers")
            numeric = float(value)
            if not math.isfinite(numeric):
                raise ValueError(f"{description} must contain only finite numbers")
            values.append(numeric)
        return values

    @staticmethod
    def _normalize_path(path: str) -> str:
        if not isinstance(path, str) or not path.strip():
            raise ValueError("path must be a non-empty string")
        return str(Path(path).expanduser().resolve())

    @staticmethod
    def _first_result_list(value: object) -> list[Any]:
        if value is None or not isinstance(value, list):
            return []
        if not value:
            return []
        first = value[0]
        return first if isinstance(first, list) else []

    @staticmethod
    def _optional_int(
        metadata: Mapping[str, Any],
        key: str,
    ) -> int | None:
        value = metadata.get(key)
        return None if value is None else int(value)

    @staticmethod
    def _optional_string(
        metadata: Mapping[str, Any],
        key: str,
    ) -> str | None:
        value = metadata.get(key)
        return None if value is None else str(value)

    @staticmethod
    def _counts_by_file(metadatas: object) -> dict[str, int]:
        if not isinstance(metadatas, list):
            return {}
        counts: dict[str, int] = {}
        for metadata in metadatas:
            if not isinstance(metadata, Mapping):
                continue
            file_path = metadata.get("file_path")
            if isinstance(file_path, str):
                counts[file_path] = counts.get(file_path, 0) + 1
        return counts
