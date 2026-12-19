import math
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from huggingface_hub import snapshot_download
from sentence_transformers import SentenceTransformer

from config import Config

InputType = Literal["query", "passage"]


class EmbeddingModel:
    def __init__(self, model_name: str = Config.DEFAULT_MODEL) -> None:
        if not isinstance(model_name, str) or not model_name.strip():
            raise ValueError("model_name must be a non-empty string")

        self._model_name = model_name.strip()
        try:
            snapshot_path, self._model = self._load_model()
        except Exception as error:
            raise RuntimeError(
                f"Could not load embedding model '{self._model_name}': {error}"
            ) from error
        self._snapshot_path = Path(snapshot_path).resolve()

        self._tokenizer = self._model.tokenizer
        dimension_getter = getattr(
            self._model,
            "get_embedding_dimension",
            self._model.get_sentence_embedding_dimension,
        )
        self._dimension = dimension_getter()
        self._max_tokens = self._resolve_max_tokens()
        if not isinstance(self._dimension, int) or self._dimension <= 0:
            raise ValueError(
                f"Embedding model '{self._model_name}' has an invalid dimension"
            )
        if self._model_name == Config.DEFAULT_MODEL:
            if self._dimension != 384:
                raise ValueError(
                    f"Embedding model '{self._model_name}' must produce 384 dimensions"
                )
            if self._max_tokens != 512:
                raise ValueError(
                    f"Embedding model '{self._model_name}' must accept 512 tokens"
                )

    def encode(
        self,
        text: str,
        input_type: InputType = "query",
    ) -> list[float]:
        vectors = self.encode_batch([text], input_type)
        return vectors[0]

    def encode_batch(
        self,
        texts: Sequence[str],
        input_type: InputType = "passage",
    ) -> list[list[float]]:
        self._validate_input_type(input_type)
        if isinstance(texts, (str, bytes)) or not isinstance(texts, Sequence):
            raise TypeError("texts must be a sequence of strings")
        if not texts:
            return []

        validated = [self._validate_text(text) for text in texts]
        prepared = [self._prepare_text(text, input_type) for text in validated]
        for text in prepared:
            self._validate_token_count(text)

        try:
            encoded = self._model.encode(
                prepared,
                batch_size=min(32, len(prepared)),
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except Exception as error:
            raise RuntimeError(
                f"Could not generate embeddings with '{self._model_name}'"
            ) from error

        try:
            rows = encoded.tolist()
        except AttributeError as error:
            raise RuntimeError(
                f"Embedding model '{self._model_name}' returned an invalid result"
            ) from error
        if len(rows) != len(prepared):
            raise ValueError(
                "Embedding model returned a different number of vectors than inputs"
            )
        return [self._validate_vector(row) for row in rows]

    def count_tokens(
        self,
        text: str,
        input_type: InputType = "passage",
    ) -> int:
        self._validate_input_type(input_type)
        prepared = self._prepare_text(self._validate_text(text), input_type)
        return self._count_prepared_tokens(prepared)

    def get_dimension(self) -> int:
        return self._dimension

    def get_max_tokens(self) -> int:
        return self._max_tokens

    def get_model_name(self) -> str:
        return self._model_name

    def get_snapshot_path(self) -> Path:
        return self._snapshot_path

    def _load_model(self) -> tuple[str, SentenceTransformer]:
        local_error: Exception | None = None
        try:
            snapshot_path = snapshot_download(
                repo_id=self._model_name,
                local_files_only=True,
            )
            return (
                snapshot_path,
                SentenceTransformer(snapshot_path, local_files_only=True),
            )
        except Exception as error:
            local_error = error

        if self._offline_mode_enabled():
            raise RuntimeError(
                "the local snapshot is absent, incomplete, or could not be loaded "
                "while offline"
            ) from local_error

        try:
            snapshot_path = snapshot_download(
                repo_id=self._model_name,
                force_download=True,
            )
            return (
                snapshot_path,
                SentenceTransformer(snapshot_path, local_files_only=True),
            )
        except Exception as download_error:
            raise RuntimeError(
                "the model is not cached and the initial download failed"
            ) from download_error

    def _resolve_max_tokens(self) -> int:
        candidates = (
            getattr(self._tokenizer, "model_max_length", None),
            getattr(self._model, "max_seq_length", None),
        )
        valid = [
            value
            for value in candidates
            if isinstance(value, int) and 0 < value < 1_000_000
        ]
        if not valid:
            raise ValueError(
                f"Could not determine the token limit for '{self._model_name}'"
            )
        return min(valid)

    def _validate_token_count(self, prepared_text: str) -> None:
        token_count = self._count_prepared_tokens(prepared_text)
        if token_count > self._max_tokens:
            raise ValueError(
                f"Input contains {token_count} tokens, exceeding the model limit "
                f"of {self._max_tokens}"
            )

    def _count_prepared_tokens(self, prepared_text: str) -> int:
        tokenized = self._tokenizer(
            prepared_text,
            add_special_tokens=True,
            truncation=False,
            return_attention_mask=False,
            return_token_type_ids=False,
        )
        input_ids = tokenized.get("input_ids")
        if input_ids is None:
            raise ValueError(
                f"Tokenizer for '{self._model_name}' did not return input IDs"
            )
        return len(input_ids)

    def _validate_vector(self, vector: object) -> list[float]:
        if isinstance(vector, (str, bytes)) or not isinstance(vector, Sequence):
            raise ValueError("Embedding model returned an invalid vector")
        values = [float(value) for value in vector]
        if len(values) != self._dimension:
            raise ValueError(
                f"Embedding model returned {len(values)} dimensions; "
                f"expected {self._dimension}"
            )
        if any(not math.isfinite(value) for value in values):
            raise ValueError("Embedding model returned a non-finite value")
        return values

    @staticmethod
    def _validate_input_type(input_type: str) -> None:
        if input_type not in ("query", "passage"):
            raise ValueError("input_type must be 'query' or 'passage'")

    @staticmethod
    def _validate_text(text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if not text.strip():
            raise ValueError("text must not be empty")
        return text

    @staticmethod
    def _prepare_text(text: str, input_type: InputType) -> str:
        return f"{input_type}: {text}"

    @staticmethod
    def _offline_mode_enabled() -> bool:
        return any(
            os.environ.get(name, "").strip().lower()
            in {"1", "true", "yes", "on"}
            for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")
        )

