import hashlib
import re
from collections.abc import Callable
from pathlib import Path
from typing import Mapping

from models.chunk_model import ChunkModel


class TextChunker:
    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        if not isinstance(chunk_size, int) or isinstance(chunk_size, bool) or chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if (
            not isinstance(chunk_overlap, int)
            or isinstance(chunk_overlap, bool)
            or not 0 <= chunk_overlap < chunk_size
        ):
            raise ValueError(
                "chunk_overlap must be zero or greater and less than chunk_size"
            )
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap

    def split(
        self,
        text: str,
        source_metadata: Mapping[str, object],
        token_counter: Callable[[str], int] | None = None,
        max_tokens: int | None = None,
    ) -> list[ChunkModel]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if not text:
            return []
        if (token_counter is None) != (max_tokens is None):
            raise ValueError("token_counter and max_tokens must be provided together")
        if token_counter is not None and (
            not isinstance(max_tokens, int)
            or isinstance(max_tokens, bool)
            or max_tokens <= 0
        ):
            raise ValueError("max_tokens must be a positive integer")

        file_path = str(Path(str(source_metadata["file_path"])).expanduser().resolve())
        start_index = source_metadata.get("chunk_index_start", 0)
        if (
            not isinstance(start_index, int)
            or isinstance(start_index, bool)
            or start_index < 0
        ):
            raise ValueError("chunk_index_start must be a non-negative integer")

        chunks: list[ChunkModel] = []
        start = 0
        chunk_index = start_index
        while start < len(text):
            end = self._find_end(
                text,
                start,
                token_counter,
                max_tokens,
            )

            chunk_text = text[start:end]
            chunk = ChunkModel(
                id=self._build_identifier(file_path, chunk_index),
                file_path=file_path,
                text=chunk_text,
                chunk_index=chunk_index,
                page=self._optional_int(source_metadata, "page"),
                slide=self._optional_int(source_metadata, "slide"),
                embedding=None,
                section=self._optional_string(source_metadata, "section"),
            )
            chunk.validate()
            chunks.append(chunk)

            if end >= len(text):
                break

            next_start = self._calculate_next_start(end)
            start = max(start + 1, next_start)
            chunk_index += 1

        return chunks

    def _find_end(
        self,
        text: str,
        start: int,
        token_counter: Callable[[str], int] | None,
        max_tokens: int | None,
    ) -> int:
        if len(text) - start <= self._chunk_size:
            character_end = len(text)
        else:
            character_end = self._find_split_point(
                text, start, self._chunk_size
            )
        if token_counter is None:
            return character_end

        if self._fits_token_limit(
            text[start:character_end], token_counter, max_tokens
        ):
            return character_end

        low = start + 1
        high = character_end - 1
        valid_end = start
        while low <= high:
            middle = (low + high) // 2
            if self._fits_token_limit(
                text[start:middle], token_counter, max_tokens
            ):
                valid_end = middle
                low = middle + 1
            else:
                high = middle - 1
        if valid_end == start:
            raise ValueError(
                "Text contains a unit that exceeds the model token limit"
            )

        split_end = self._find_split_point(text, start, valid_end - start)
        if split_end <= valid_end and self._fits_token_limit(
            text[start:split_end], token_counter, max_tokens
        ):
            return split_end
        return valid_end

    @staticmethod
    def _fits_token_limit(
        text: str,
        token_counter: Callable[[str], int],
        max_tokens: int | None,
    ) -> bool:
        count = token_counter(text)
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise ValueError("token_counter must return a non-negative integer")
        if max_tokens is None:
            raise ValueError("max_tokens is required for token-aware splitting")
        return count <= max_tokens

    def _find_split_point(self, text: str, start: int, max_length: int) -> int:
        limit = min(start + max_length, len(text))
        minimum = start + max(1, max_length // 2)

        paragraph_end = text.rfind("\n\n", minimum, limit)
        if paragraph_end >= 0:
            return paragraph_end + 2

        sentence_end = max(
            (
                match.end()
                for match in re.finditer(r"[.!?](?:[ \t]+|\n)", text[start:limit])
                if start + match.end() >= minimum
            ),
            default=-1,
        )
        if sentence_end >= 0:
            return start + sentence_end

        word_end = -1
        for match in re.finditer(r"\s+", text[minimum:limit]):
            word_end = minimum + match.start()
        if word_end >= 0:
            return word_end
        return limit

    def _calculate_next_start(self, chunk_end: int) -> int:
        return max(0, chunk_end - self._chunk_overlap)

    @staticmethod
    def _build_identifier(file_path: str, chunk_index: int) -> str:
        return hashlib.sha256(
            f"{file_path}:{chunk_index}".encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _optional_int(
        source_metadata: Mapping[str, object],
        key: str,
    ) -> int | None:
        value = source_metadata.get(key)
        return None if value is None else int(value)

    @staticmethod
    def _optional_string(
        source_metadata: Mapping[str, object],
        key: str,
    ) -> str | None:
        value = source_metadata.get(key)
        return None if value is None else str(value)
