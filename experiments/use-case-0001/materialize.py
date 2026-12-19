#!/usr/bin/env python3
import argparse
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path


CASE_ID = "use-case-0001"
REVISION = "9168476d302ec6e1d4368ce3f22b075b7fcbcc8c"
SOURCE_FILE = "train.jsonl"
SOURCE_SHA256 = "8b6f00531d2cc58ca47ae7d3d8d6b7bb8a0948a8822f224afbecd6f4a2dae60d"
SOURCE_URL = (
    "https://huggingface.co/datasets/Aryanp088/StratRAG/"
    f"resolve/{REVISION}/{SOURCE_FILE}?download=true"
)
SEED = "semantic-search/plan-0011/use-case-0001/v1"
QUERY_COUNT = 20
EXPECTED_UNIVERSE_COUNT = 2_000
CANDIDATES_PER_QUERY = 15
RELEVANT_PER_QUERY = 2


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Materialize the Plan 0011 StratRAG subset outside Git."
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Destination outside the repository.",
    )
    return parser.parse_args()


def repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def validate_output(output: Path) -> Path:
    destination = output.expanduser().resolve()
    repository = repository_root()
    if destination == repository or repository in destination.parents:
        raise ValueError(
            "The output must be outside the repository because StratRAG "
            "texts are not approved for versioning."
        )
    return destination


def ensure_source(output: Path) -> Path:
    source_dir = output / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    source_path = source_dir / SOURCE_FILE
    if source_path.exists():
        actual = sha256_bytes(source_path.read_bytes())
        if actual != SOURCE_SHA256:
            raise RuntimeError(
                f"Existing {source_path} has SHA-256 {actual}; "
                f"expected {SOURCE_SHA256}"
            )
        return source_path

    try:
        with urllib.request.urlopen(SOURCE_URL) as response:
            data = response.read()
    except Exception as error:
        raise RuntimeError(f"Could not download pinned StratRAG source: {SOURCE_URL}") from error

    actual = sha256_bytes(data)
    if actual != SOURCE_SHA256:
        raise RuntimeError(
            f"Downloaded source has SHA-256 {actual}; expected {SOURCE_SHA256}"
        )
    source_path.write_bytes(data)
    return source_path


def load_source(source_path: Path) -> list[dict]:
    rows = []
    with source_path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise RuntimeError(
                    f"Invalid JSON on line {line_number} of {source_path}"
                ) from error
            rows.append(row)
    if len(rows) != EXPECTED_UNIVERSE_COUNT:
        raise RuntimeError(
            f"Expected {EXPECTED_UNIVERSE_COUNT} source rows, got {len(rows)}"
        )
    return rows


def select_rows(rows: list[dict]) -> list[dict]:
    eligible = [
        row
        for row in rows
        if len(row.get("doc_pool") or []) == CANDIDATES_PER_QUERY
        and len(row.get("gold_doc_indices") or []) == RELEVANT_PER_QUERY
    ]
    if len(eligible) != EXPECTED_UNIVERSE_COUNT:
        raise RuntimeError(
            f"Expected {EXPECTED_UNIVERSE_COUNT} structurally eligible rows, "
            f"got {len(eligible)}"
        )

    return sorted(
        eligible,
        key=lambda row: (
            sha256_bytes(f"{SEED}|{row['id']}".encode("utf-8")),
            row["id"],
        ),
    )[:QUERY_COUNT]


def safe_filename(doc_id: str) -> str:
    return f"doc-{sha256_bytes(doc_id.encode('utf-8'))[:20]}.txt"


def write_jsonl(path: Path, values: list[dict]) -> None:
    content = "".join(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n"
        for value in values
    )
    path.write_text(content, encoding="utf-8")


def recreate_directory(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)


def materialize(output: Path, source_path: Path, selected: list[dict]) -> dict:
    corpus_dir = output / "corpus"
    controlled_dir = output / "controlled"
    recreate_directory(corpus_dir)
    recreate_directory(controlled_dir)

    queries: list[dict] = []
    qrels: list[dict] = []
    documents: list[dict] = []
    controlled: list[dict] = []
    hashes_by_doc_id: dict[str, str] = {}
    filenames_by_doc_id: dict[str, str] = {}

    for row in selected:
        query_id = row["id"]
        pool = row["doc_pool"]
        gold_indices = row["gold_doc_indices"]
        if sorted(gold_indices) != [0, 1]:
            raise RuntimeError(
                f"{query_id} does not preserve gold_doc_indices=[0, 1]"
            )

        view_dir = controlled_dir / query_id
        view_dir.mkdir()
        candidates: list[dict] = []
        relevant_doc_ids: list[str] = []

        for position, document in enumerate(pool):
            doc_id = document["doc_id"]
            text_bytes = document["text"].encode("utf-8")
            text_hash = sha256_bytes(text_bytes)
            if doc_id in hashes_by_doc_id and hashes_by_doc_id[doc_id] != text_hash:
                raise RuntimeError(
                    f"Document ID collision with different content: {doc_id}"
                )
            hashes_by_doc_id[doc_id] = text_hash

            filename = safe_filename(doc_id)
            previous_filename = filenames_by_doc_id.setdefault(doc_id, filename)
            if previous_filename != filename:
                raise RuntimeError(f"Unstable filename for document ID: {doc_id}")

            corpus_file = corpus_dir / filename
            if corpus_file.exists():
                if corpus_file.read_bytes() != text_bytes:
                    raise RuntimeError(
                        f"Global corpus content mismatch for document ID: {doc_id}"
                    )
            else:
                corpus_file.write_bytes(text_bytes)
                documents.append(
                    {
                        "doc_id": doc_id,
                        "filename": filename,
                        "text_sha256": text_hash,
                        "byte_length": len(text_bytes),
                    }
                )

            (view_dir / filename).write_bytes(text_bytes)
            candidates.append(
                {
                    "position": position,
                    "doc_id": doc_id,
                    "filename": filename,
                    "text_sha256": text_hash,
                }
            )
            if position in gold_indices:
                relevant_doc_ids.append(doc_id)
                qrels.append(
                    {
                        "query_id": query_id,
                        "doc_id": doc_id,
                        "relevance": 1,
                        "original_relevance": 1,
                        "label": "relevant",
                        "source_relation": "gold_doc_indices",
                    }
                )

        if len(relevant_doc_ids) != RELEVANT_PER_QUERY:
            raise RuntimeError(
                f"{query_id} has {len(relevant_doc_ids)} relevant documents"
            )
        queries.append(
            {
                "query_id": query_id,
                "text": row["query"],
                "source_split": "train",
                "source_record_id": query_id,
                "question_type": row.get("metadata", {}).get("question_type"),
                "reference_answer_sha256": sha256_bytes(
                    row["reference_answer"].encode("utf-8")
                ),
            }
        )
        controlled.append(
            {
                "query_id": query_id,
                "candidate_count": len(candidates),
                "candidate_doc_ids": [item["doc_id"] for item in candidates],
                "candidate_filenames": [item["filename"] for item in candidates],
                "candidates": candidates,
                "relevant_doc_ids": relevant_doc_ids,
            }
        )

    candidate_entries = sum(item["candidate_count"] for item in controlled)
    if candidate_entries != 300:
        raise RuntimeError(
            f"Expected 300 candidate entries, got {candidate_entries}"
        )
    if len(documents) > 300:
        raise RuntimeError(f"Unique corpus exceeds 300 documents: {len(documents)}")
    if len(queries) != QUERY_COUNT or len(qrels) != 40:
        raise RuntimeError(
            f"Expected 20 queries and 40 qrels, got {len(queries)} and {len(qrels)}"
        )

    queries_path = output / "queries.jsonl"
    qrels_path = output / "qrels.jsonl"
    write_jsonl(queries_path, queries)
    write_jsonl(qrels_path, qrels)
    documents.sort(key=lambda item: item["doc_id"])
    selected_query_ids = [row["id"] for row in selected]
    controlled_hash_input = "".join(
        json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
        for item in controlled
    ).encode("utf-8")
    metadata = {
        "schema_version": "1.0",
        "case_id": CASE_ID,
        "stage": "constructed-outside-repository",
        "revision": REVISION,
        "source_file": SOURCE_FILE,
        "source_sha256": sha256_bytes(source_path.read_bytes()),
        "source_byte_length": source_path.stat().st_size,
        "seed": SEED,
        "eligible_universe_query_count": EXPECTED_UNIVERSE_COUNT,
        "selected_query_count": len(queries),
        "candidate_entries": candidate_entries,
        "unique_document_count": len(documents),
        "qrel_count": len(qrels),
        "selected_query_ids": selected_query_ids,
        "selected_ids_sha256": sha256_bytes(
            "\n".join(selected_query_ids).encode("utf-8")
        ),
        "queries_sha256": sha256_bytes(queries_path.read_bytes()),
        "qrels_sha256": sha256_bytes(qrels_path.read_bytes()),
        "controlled_metadata_sha256": sha256_bytes(controlled_hash_input),
        "controlled": controlled,
        "documents": documents,
    }
    return metadata


def main() -> None:
    args = parse_args()
    output = validate_output(args.output)
    output.mkdir(parents=True, exist_ok=True)
    source_path = ensure_source(output)
    selected = select_rows(load_source(source_path))
    metadata = materialize(output, source_path, selected)
    metadata_path = output / "selection-metadata.json"
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output": str(output),
                "selected_query_count": metadata["selected_query_count"],
                "unique_document_count": metadata["unique_document_count"],
                "qrel_count": metadata["qrel_count"],
                "selected_ids_sha256": metadata["selected_ids_sha256"],
                "queries_sha256": metadata["queries_sha256"],
                "qrels_sha256": metadata["qrels_sha256"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
