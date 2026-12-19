import math
import os
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from catalog.tracked_files import FileCatalog
from config import Config
from embedding_model import EmbeddingModel
from file_system import FileSystem
from models.chunk_model import ChunkModel
from models.file_model import FileModel
from vector_store import VectorStore


@dataclass(frozen=True)
class SearchFragment:
    text: str
    score: float
    chunk_index: int
    page: int | None
    slide: int | None
    section: str | None


@dataclass(frozen=True)
class SearchResult:
    path: str
    score: float
    fragments: list[SearchFragment]


class SemanticSearch:
    def __init__(
        self,
        model: str,
        config: Config | None = None,
        embedding_model: EmbeddingModel | None = None,
    ) -> None:
        if not isinstance(model, str) or not model.strip():
            raise ValueError("model must be a non-empty string")

        self._model = model.strip()
        self._config = config or Config()
        self._file_system = FileSystem(self._config)
        self._embedding_model = (
            embedding_model
            if embedding_model is not None
            else EmbeddingModel(self._model)
        )
        self._validate_embedding_model()
        self._vector_store = VectorStore(self._model, self._config)

    def _validate_embedding_model(self) -> None:
        get_name = getattr(self._embedding_model, "get_model_name", None)
        if callable(get_name) and get_name() != self._model:
            raise ValueError(
                "Embedding model does not match the semantic search model"
            )

    def search(
        self,
        prompt: str,
        path: str | os.PathLike[str],
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: Iterable[str] | str | None = None,
        min_score: float = 0.0,
        top: int | None = None,
    ) -> list[SearchResult]:
        self._validate_prompt(prompt)
        root = self._file_system.normalize_path(path)
        depth_limit = self._normalize_depth(recursive, max_depth)
        normalized_extensions = self._normalize_extensions(extensions)
        minimum_score = self._validate_min_score(min_score)
        result_limit = self._resolve_top(top)

        with self._file_system.model_write_lock(self._model):
            if self._file_system.read_sync_journal(self._model) is not None:
                raise RuntimeError(
                    f"Search index for model '{self._model}' has a pending "
                    "synchronization journal"
                )

            catalog = FileCatalog(self._model, self._config)
            try:
                eligible = self._eligible_files(
                    catalog.list_all(),
                    root,
                    depth_limit,
                    normalized_extensions,
                )
                if not eligible:
                    return []

                embedding = self._embedding_model.encode(
                    prompt,
                    input_type="query",
                )
                expected_chunks = sum(file.chunk_count for file in eligible)
                filters = self._build_filters(eligible, normalized_extensions)
                ranked_chunks = self._vector_store.search(
                    embedding,
                    expected_chunks,
                    filters,
                )
                self._verify_exact_retrieval(
                    ranked_chunks,
                    eligible,
                    expected_chunks,
                    filters,
                )
                return self._build_results(
                    ranked_chunks,
                    minimum_score,
                    result_limit,
                )
            finally:
                catalog.close()

    @staticmethod
    def _validate_prompt(prompt: object) -> None:
        if not isinstance(prompt, str):
            raise TypeError("prompt must be a string")
        if not prompt.strip():
            raise ValueError("prompt must not be empty")

    @staticmethod
    def _normalize_depth(recursive: object, max_depth: object) -> int | None:
        if not isinstance(recursive, bool):
            raise ValueError("recursive must be a boolean")
        if max_depth is not None and (
            not isinstance(max_depth, int)
            or isinstance(max_depth, bool)
            or max_depth < 0
        ):
            raise ValueError("max_depth must be zero or greater")
        if max_depth is not None:
            return max_depth
        return None if recursive else 0

    def _normalize_extensions(
        self,
        extensions: object,
    ) -> frozenset[str]:
        if extensions is None:
            return frozenset(self._config.get_supported_extensions())
        if isinstance(extensions, str):
            values = extensions.split(",")
        elif (
            isinstance(extensions, Iterable)
            and not isinstance(extensions, (bytes, bytearray))
        ):
            values = extensions
        else:
            raise TypeError("extensions must be a string or iterable of strings")

        normalized = set()
        for extension in values:
            if not isinstance(extension, str):
                raise TypeError("extensions must contain strings")
            cleaned = extension.strip().lower()
            if not cleaned:
                continue
            normalized.add(
                cleaned if cleaned.startswith(".") else f".{cleaned}"
            )
        if not normalized:
            raise ValueError("extensions must contain a supported format")

        unsupported = normalized - set(self._config.get_supported_extensions())
        if unsupported:
            raise ValueError(
                f"Unsupported search extension(s): {sorted(unsupported)}"
            )
        return frozenset(normalized)

    @staticmethod
    def _validate_min_score(min_score: object) -> float:
        if (
            not isinstance(min_score, (int, float))
            or isinstance(min_score, bool)
            or not math.isfinite(min_score)
            or not 0.0 <= min_score <= 1.0
        ):
            raise ValueError("min_score must be a finite number between 0 and 1")
        return float(min_score)

    def _resolve_top(self, top: object) -> int:
        value = self._config.get_default_top() if top is None else top
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value <= 0
        ):
            raise ValueError("top must be a positive integer")
        return value

    @staticmethod
    def _eligible_files(
        files: Sequence[FileModel],
        root: Path,
        depth_limit: int | None,
        extensions: frozenset[str],
    ) -> list[FileModel]:
        eligible = []
        for file in files:
            if file.status != "ok" or file.chunk_count <= 0:
                continue
            if file.ext.lower() not in extensions:
                continue
            file_path = Path(file.path)
            try:
                relative = file_path.relative_to(root)
            except ValueError:
                continue
            directory_depth = len(relative.parent.parts)
            if depth_limit is None or directory_depth <= depth_limit:
                eligible.append(file)
        return sorted(eligible, key=lambda file: os.path.normcase(file.path))

    @staticmethod
    def _build_filters(
        eligible: Sequence[FileModel],
        extensions: frozenset[str],
    ) -> dict[str, str | list[str]]:
        filters: dict[str, str | list[str]] = {
            "file_paths": [file.path for file in eligible]
        }
        if len(extensions) == 1:
            filters["format"] = next(iter(extensions)).lstrip(".")
        return filters

    def _verify_exact_retrieval(
        self,
        ranked_chunks: Sequence[tuple[ChunkModel, float]],
        eligible: Sequence[FileModel],
        expected_chunks: int,
        filters: dict[str, str | list[str]],
    ) -> None:
        if len(ranked_chunks) != expected_chunks:
            message = (
                "Vector store returned an incomplete search result: "
                f"expected {expected_chunks} chunks, "
                f"received {len(ranked_chunks)}"
            )
            diagnose = getattr(
                self._vector_store,
                "retrieval_diagnostics",
                None,
            )
            if callable(diagnose):
                diagnostics = diagnose(
                    filters,
                    [chunk.id for chunk, _ in ranked_chunks],
                )
                expected_by_file = {
                    file.path: file.chunk_count for file in eligible
                }
                stored_by_file = diagnostics["stored_by_file"]
                inconsistent_files = []
                if isinstance(stored_by_file, dict):
                    inconsistent_files = [
                        {
                            "path": path,
                            "expected": expected,
                            "stored": stored_by_file.get(path, 0),
                        }
                        for path, expected in expected_by_file.items()
                        if stored_by_file.get(path, 0) != expected
                    ][:10]
                message = (
                    f"{message}. Diagnostics: "
                    f"filtered={diagnostics['filtered_chunk_count']}, "
                    f"unique={diagnostics['unique_returned_count']}, "
                    f"duplicates={diagnostics['duplicate_returned_count']}, "
                    f"missing={diagnostics['missing_count']}, "
                    f"missing_ids={diagnostics['missing_ids']}, "
                    f"inconsistent_files={inconsistent_files}"
                )
            raise RuntimeError(message)

        expected_by_path = {file.path: file.chunk_count for file in eligible}
        actual_by_path = {path: 0 for path in expected_by_path}
        seen_ids = set()
        for chunk, score in ranked_chunks:
            if chunk.file_path not in expected_by_path:
                raise RuntimeError(
                    "Vector store returned a chunk outside the requested scope"
                )
            if chunk.id in seen_ids:
                raise RuntimeError(
                    f"Vector store returned duplicate chunk '{chunk.id}'"
                )
            seen_ids.add(chunk.id)
            if (
                not isinstance(score, (int, float))
                or isinstance(score, bool)
                or not math.isfinite(score)
                or not 0.0 <= score <= 1.0
            ):
                raise RuntimeError("Vector store returned an invalid chunk score")
            actual_by_path[chunk.file_path] += 1
        if actual_by_path != expected_by_path:
            raise RuntimeError(
                "Vector store returned inconsistent per-file chunk counts"
            )

    @staticmethod
    def _build_results(
        ranked_chunks: Sequence[tuple[ChunkModel, float]],
        min_score: float,
        top: int,
    ) -> list[SearchResult]:
        grouped: dict[str, list[SearchFragment]] = {}
        for chunk, score in ranked_chunks:
            if score < min_score:
                continue
            fragment = SearchFragment(
                text=chunk.text,
                score=float(score),
                chunk_index=chunk.chunk_index,
                page=chunk.page,
                slide=chunk.slide,
                section=chunk.section,
            )
            grouped.setdefault(chunk.file_path, []).append(fragment)

        results = []
        for path, fragments in grouped.items():
            fragments.sort(
                key=lambda fragment: (
                    -fragment.score,
                    fragment.chunk_index,
                )
            )
            results.append(
                SearchResult(
                    path=path,
                    score=max(fragment.score for fragment in fragments),
                    fragments=fragments,
                )
            )
        results.sort(key=lambda result: (-result.score, os.path.normcase(result.path)))
        return results[:top]
