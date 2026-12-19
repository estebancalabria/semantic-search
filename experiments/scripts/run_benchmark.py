#!/usr/bin/env python3
import argparse
import hashlib
import json
import platform
import sys
import time
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any
from uuid import uuid4


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from config import Config
from embedding_model import EmbeddingModel
from index_synchronizer import IndexSynchronizer
from semantic_search import SearchResult, SemanticSearch

try:
    from .evaluate_benchmark import aggregate_summary, rank_and_evaluate
except ImportError:
    from evaluate_benchmark import aggregate_summary, rank_and_evaluate


STRATEGIES = ("R0", "R1", "R2")
def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not load JSON from {path}") from error
    if not isinstance(value, dict):
        raise RuntimeError(f"{path} must contain a JSON object")
    return value


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(),
        start=1,
    ):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as error:
            raise RuntimeError(f"Invalid JSON at {path}:{line_number}") from error
        if not isinstance(value, dict):
            raise RuntimeError(f"{path}:{line_number} must contain an object")
        rows.append(value)
    return rows


def validate_external_path(path: Path, description: str) -> Path:
    resolved = path.expanduser().resolve()
    repository = REPOSITORY_ROOT.resolve()
    if resolved == repository or repository in resolved.parents:
        raise ValueError(f"{description} must be outside the repository: {resolved}")
    return resolved


def validate_materialized_corpus(
    materialized_root: Path,
    case_root: Path,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    manifest = load_json(case_root / "manifest.json")
    selection = load_json(case_root / "selection.json")
    expected_selection_hash = manifest["selection"]["selection_file_sha256"].lower()
    actual_selection_hash = sha256_file(case_root / "selection.json").lower()
    if actual_selection_hash != expected_selection_hash:
        raise RuntimeError(
            "Selection metadata hash mismatch: "
            f"expected {expected_selection_hash}, got {actual_selection_hash}"
        )

    queries_path = materialized_root / "queries.jsonl"
    qrels_path = materialized_root / "qrels.jsonl"
    selection_counts = manifest.get("construction", selection)
    for path, expected in (
        (queries_path, selection_counts["queries_sha256"]),
        (qrels_path, selection_counts["qrels_sha256"]),
    ):
        if not path.is_file():
            raise RuntimeError(f"Required materialized file is missing: {path}")
        actual = sha256_file(path)
        if actual.lower() != str(expected).lower():
            raise RuntimeError(
                f"Hash mismatch for {path.name}: expected {expected}, got {actual}"
            )

    queries = load_jsonl(queries_path)
    qrels = load_jsonl(qrels_path)
    if len(queries) != int(selection["selected_query_count"]):
        raise RuntimeError(
            f"Expected {selection['selected_query_count']} queries, "
            f"got {len(queries)}"
        )
    if len(qrels) != int(selection["qrel_count"]):
        raise RuntimeError(
            f"Expected {selection['qrel_count']} qrels, got {len(qrels)}"
        )
    query_ids = [row["query_id"] for row in queries]
    if query_ids != selection["selected_query_ids"]:
        raise RuntimeError("Materialized query order does not match the selected IDs")

    corpus_dir = materialized_root / "corpus"
    controlled_dir = materialized_root / "controlled"
    documents = selection.get("documents")
    controlled = selection.get("controlled", [])
    if (
        not isinstance(documents, list)
        or len(documents) != int(selection["unique_document_count"])
    ):
        raise RuntimeError("Selection document count does not match metadata")
    if manifest["case_id"] == "use-case-0001" and len(controlled) != 20:
        raise RuntimeError("StratRAG selection must contain 20 controlled views")

    document_filenames = set()
    for document in documents:
        filename = str(document["filename"])
        path = corpus_dir / filename
        if not path.is_file():
            raise RuntimeError(f"Missing global corpus document: {filename}")
        actual = sha256_file(path)
        if actual != document["text_sha256"]:
            raise RuntimeError(f"Corpus hash mismatch for {filename}")
        document_filenames.add(filename)
    actual_global_files = {
        path.name for path in corpus_dir.glob("*.txt") if path.is_file()
    }
    if actual_global_files != document_filenames:
        raise RuntimeError("Global corpus contains unexpected or missing TXT files")

    by_filename = {document["filename"]: document for document in documents}
    for view in controlled:
        query_id = str(view["query_id"])
        view_dir = controlled_dir / query_id
        if len(view.get("candidate_filenames", [])) != 15:
            raise RuntimeError(
                f"Controlled view {query_id} does not contain 15 candidates"
            )
        expected_files = set(view["candidate_filenames"])
        actual_files = {path.name for path in view_dir.glob("*.txt")}
        if actual_files != expected_files:
            raise RuntimeError(
                f"Controlled view {query_id} has unexpected or missing files"
            )
        for filename in expected_files:
            actual = sha256_file(view_dir / filename)
            if actual != by_filename[filename]["text_sha256"]:
                raise RuntimeError(
                    f"Controlled hash mismatch for {query_id}/{filename}"
                )

    return manifest, selection, queries, qrels


def build_qrels(
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, float]]:
    output: dict[str, dict[str, float]] = {}
    for row in rows:
        query_id = str(row["query_id"])
        doc_id = str(row["doc_id"])
        value = float(row["relevance"])
        if value <= 0:
            continue
        output.setdefault(query_id, {})[doc_id] = value
    return output


def result_to_candidates(
    results: Sequence[SearchResult],
    filename_to_doc_id: Mapping[str, str],
) -> list[dict[str, Any]]:
    candidates = []
    for result in results:
        filename = Path(result.path).name
        try:
            doc_id = filename_to_doc_id[filename]
        except KeyError as error:
            raise RuntimeError(
                f"Recovered unexpected file without a corpus ID: {filename}"
            ) from error
        fragments = sorted(
            result.fragments,
            key=lambda fragment: (
                -fragment.score,
                fragment.chunk_index,
            ),
        )
        candidates.append(
            {
                "doc_id": doc_id,
                "filename": filename,
                "chunk_count": len(fragments),
                "chunk_scores": [fragment.score for fragment in fragments],
                "chunks": [
                    {
                        "chunk_index": fragment.chunk_index,
                        "score": fragment.score,
                        "page": fragment.page,
                        "slide": fragment.slide,
                        "section": fragment.section,
                    }
                    for fragment in fragments
                ],
            }
        )
    return candidates


def document_map(
    selection: Mapping[str, Any],
) -> dict[str, str]:
    return {
        str(document["filename"]): str(document["doc_id"])
        for document in selection["documents"]
    }


def query_map(
    queries: Sequence[Mapping[str, Any]],
) -> dict[str, Mapping[str, Any]]:
    return {str(query["query_id"]): query for query in queries}


def dependency_versions() -> dict[str, str]:
    output: dict[str, str] = {"python": platform.python_version()}
    for package in (
        "chromadb",
        "huggingface-hub",
        "sentence-transformers",
    ):
        try:
            output[package] = version(package)
        except PackageNotFoundError:
            output[package] = "not-installed"
    return output


def snapshot_revision(model: EmbeddingModel) -> str:
    snapshot_path = model.get_snapshot_path()
    name = snapshot_path.name
    if not name or len(name) < 8:
        return "local-snapshot"
    return name


def execute_modality(
    *,
    modality: str,
    search: SemanticSearch,
    queries: Sequence[Mapping[str, Any]],
    qrels: Mapping[str, Mapping[str, float]],
    selection: Mapping[str, Any],
    materialized_root: Path,
    run_id: str,
    case_id: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    filename_to_doc_id = document_map(selection)
    controlled_by_query = {
        str(item["query_id"]): item for item in selection.get("controlled", [])
    }
    query_by_id = query_map(queries)
    expected_query_ids = set(query_by_id)
    if modality == "controlled" and set(controlled_by_query) != expected_query_ids:
        raise RuntimeError("Controlled metadata and materialized queries differ")

    rows = []
    chunk_counts = []
    durations = []
    for query in queries:
        query_id = str(query["query_id"])
        if modality == "controlled":
            expected_filenames = controlled_by_query[query_id][
                "candidate_filenames"
            ]
            search_path = materialized_root / "controlled" / query_id
        elif modality == "global":
            expected_filenames = [
                str(document["filename"]) for document in selection["documents"]
            ]
            search_path = materialized_root / "corpus"
        else:
            raise ValueError(f"Unsupported modality: {modality}")

        expected_doc_ids = sorted(filename_to_doc_id[name] for name in expected_filenames)
        started = time.perf_counter()
        results = search.search(
            str(query["text"]),
            search_path,
            recursive=False,
            extensions=["txt"],
            min_score=0.0,
            top=len(expected_doc_ids),
        )
        duration = time.perf_counter() - started
        candidates = result_to_candidates(results, filename_to_doc_id)
        recovered_doc_ids = sorted(item["doc_id"] for item in candidates)
        if recovered_doc_ids != expected_doc_ids:
            missing = sorted(set(expected_doc_ids) - set(recovered_doc_ids))
            unexpected = sorted(set(recovered_doc_ids) - set(expected_doc_ids))
            raise RuntimeError(
                f"Incomplete document recovery for {modality}/{query_id}: "
                f"missing={missing}, unexpected={unexpected}"
            )
        evaluations = rank_and_evaluate(candidates, qrels.get(query_id, {}))
        total_chunks = sum(len(item["chunk_scores"]) for item in candidates)
        chunk_counts.append(total_chunks)
        durations.append(duration)

        for strategy in STRATEGIES:
            evaluation = evaluations[strategy]
            ranking = []
            for item in evaluation["ranking"]:
                ranking.append(
                    {
                        "doc_id": item["doc_id"],
                        "score": item["score"],
                        "chunk_count": item["chunk_count"],
                        "chunk_scores": item["chunk_scores"],
                    }
                )
            rows.append(
                {
                    "run_id": run_id,
                    "case_id": case_id,
                    "modality": modality,
                    "strategy": strategy,
                    "query_id": query_id,
                    "candidate_count": len(candidates),
                    "expected_candidate_count": len(expected_doc_ids),
                    "chunk_count": total_chunks,
                    "duration_seconds": duration,
                    "ranking": ranking,
                    "metrics": evaluation["metrics"],
                    "omitted_relevant_doc_ids": sorted(
                        set(qrels.get(query_id, {}))
                        - {
                            item["doc_id"]
                            for item in evaluation["ranking"][:10]
                        }
                    ),
                    "judgment_policy": {
                        "missing_qrel": "unjudged",
                        "relevant": "qrel > 0",
                        "not_relevant": "explicit qrel <= 0",
                    },
                }
            )
    return rows, {
        "query_count": len(queries),
        "candidate_documents_per_query": (
            15 if modality == "controlled" else len(selection["documents"])
        ),
        "chunk_count_min": min(chunk_counts),
        "chunk_count_max": max(chunk_counts),
        "chunk_count_mean": sum(chunk_counts) / len(chunk_counts),
        "search_duration_seconds": sum(durations),
    }


def write_json(path: Path, value: Mapping[str, Any]) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    path.write_text(
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
            for row in rows
        ),
        encoding="utf-8",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a Plan 0011 retrieval evaluation."
    )
    parser.add_argument(
        "--case-id",
        choices=("use-case-0001", "use-case-0002", "use-case-0003"),
        default="use-case-0001",
    )
    parser.add_argument(
        "--materialized-root",
        type=Path,
        required=True,
        help="Materialized corpus produced for the selected use case.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="External output root for run artifacts and temporary indexes.",
    )
    parser.add_argument(
        "--modalities",
        nargs="+",
        choices=("controlled", "global"),
        default=[],
    )
    parser.add_argument(
        "--model",
        default="intfloat/multilingual-e5-small",
    )
    return parser.parse_args()


def run() -> Path:
    args = parse_args()
    if args.case_id == "use-case-0003":
        materialized_root = args.materialized_root.expanduser().resolve()
    else:
        materialized_root = validate_external_path(
            args.materialized_root,
            "materialized root",
        )
    output_root = validate_external_path(args.output, "output")
    case_root = (
        REPOSITORY_ROOT / "experiments" / args.case_id
    ).resolve()
    manifest, selection, queries, qrel_rows = validate_materialized_corpus(
        materialized_root,
        case_root,
    )
    if selection["stage"] not in {
        "constructed",
        "constructed-outside-repository",
    }:
        raise RuntimeError("Selection metadata is not from a completed stage")
    selection_counts = manifest.get("construction", selection)

    config_data = load_json(case_root / "config.json")
    if args.model != config_data["embeddings"]["model"]:
        raise ValueError("The model must match the benchmark configuration")
    modalities = list(args.modalities)
    if not modalities:
        modalities = list(config_data["modalities"])
    if args.case_id != "use-case-0001" and "controlled" in modalities:
        raise ValueError("Only use-case-0001 defines a controlled modality")

    output_root.mkdir(parents=True, exist_ok=True)
    work_root = output_root / "work"
    run_id = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "-"
        + uuid4().hex[:8]
    )
    run_root = output_root / run_id
    run_root.mkdir(parents=True)
    started = time.perf_counter()
    model = EmbeddingModel(args.model)
    qrels = build_qrels(qrel_rows)
    rows: list[dict[str, Any]] = []
    modality_runs: dict[str, Any] = {}

    for modality in modalities:
        modality_storage = work_root / args.case_id / modality / "storage"
        config = Config(
            default_model=args.model,
            chunk_size=int(config_data["chunking"]["size"]),
            chunk_overlap=int(config_data["chunking"]["overlap"]),
            storage_path=modality_storage,
        )
        synchronizer = IndexSynchronizer(
            args.model,
            config.get_chunk_size(),
            config.get_chunk_overlap(),
            config,
            model,
        )
        if modality == "controlled":
            scope = materialized_root / "controlled"
            expected_files = 300
            recursive = True
        else:
            scope = materialized_root / "corpus"
            expected_files = int(selection["unique_document_count"])
            recursive = False
        indexing_started = time.perf_counter()
        counters = synchronizer.synchronize(
            scope,
            recursive=recursive,
            extensions=["txt"],
        )
        indexing_duration = time.perf_counter() - indexing_started
        if counters["files_failed"] != 0:
            raise RuntimeError(
                f"{modality} indexing failed for {counters['files_failed']} files"
            )
        if counters["files_scanned"] != expected_files:
            raise RuntimeError(
                f"{modality} indexing mismatch: expected {expected_files}, "
                f"scanned {counters['files_scanned']}, counters={counters}"
            )

        semantic_search = SemanticSearch(args.model, config, model)
        modality_rows, execution = execute_modality(
            modality=modality,
            search=semantic_search,
            queries=queries,
            qrels=qrels,
            selection=selection,
            materialized_root=materialized_root,
            run_id=run_id,
            case_id=args.case_id,
        )
        rows.extend(modality_rows)
        modality_runs[modality] = {
            **execution,
            "indexing": {
                **counters,
                "duration_seconds": indexing_duration,
            },
        }

    summary = aggregate_summary(rows)
    run = {
        "schema_version": "1.0",
        "run_id": run_id,
        "case_id": args.case_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": time.perf_counter() - started,
        "dataset": {
            "name": manifest["dataset"]["name"],
            "revision": manifest["dataset"].get("revision"),
            "split": manifest["dataset"]["split"],
            "source_sha256": manifest["dataset"].get("source_sha256"),
            "selection_file_sha256": manifest["selection"][
                "selection_file_sha256"
            ],
            "selected_ids_sha256": manifest["selection"][
                "selected_ids_sha256"
            ],
            "queries_sha256": selection_counts["queries_sha256"],
            "qrels_sha256": selection_counts["qrels_sha256"],
            "query_count": selection["selected_query_count"],
            "unique_document_count": selection["unique_document_count"],
            "qrel_count": selection["qrel_count"],
        },
        "model": {
            "name": args.model,
            "snapshot_revision": snapshot_revision(model),
            "dimension": model.get_dimension(),
            "max_tokens": model.get_max_tokens(),
            "normalize_embeddings": True,
            "query_prefix": "query: ",
            "passage_prefix": "passage: ",
        },
        "chunking": config_data["chunking"],
        "vector_store": config_data["vector_store"],
        "search": config_data["search"],
        "modalities": modalities,
        "strategies": list(STRATEGIES),
        "metrics": list(("Precision@5", "Recall@5", "MRR@10", "nDCG@10")),
        "dependencies": dependency_versions(),
        "platform": platform.platform(),
        "modality_runs": modality_runs,
        "complete_recovery_required": True,
        "contains_protected_text": False,
        "contains_private_paths": False,
    }

    write_json(run_root / "run.json", run)
    write_json(run_root / "summary.json", summary)
    write_jsonl(run_root / "per_query.jsonl", rows)
    print(
        json.dumps(
            {
                "run_id": run_id,
                "output": str(run_root),
                "rows": len(rows),
                "modalities": modalities,
            },
            indent=2,
        )
    )
    return run_root


if __name__ == "__main__":
    run()
