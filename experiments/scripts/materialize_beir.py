#!/usr/bin/env python3
import argparse
import csv
import hashlib
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CASES = {
    "use-case-0002": {
        "dataset": "nfcorpus",
        "archive_md5": "a89dba18a62ef92f7d323ec890a0d38d",
        "url": (
            "https://public.ukp.informatik.tu-darmstadt.de/"
            "thakur/BEIR/datasets/nfcorpus.zip"
        ),
        "query_seed": "semantic-search/plan-0011/use-case-0002/v1",
        "distractor_seed": (
            "semantic-search/plan-0011/use-case-0002/v1|distractors"
        ),
        "redistribution_allowed": False,
    },
    "use-case-0003": {
        "dataset": "scifact",
        "archive_md5": "5f7d1de60b170fc8027bb7898e2efca1",
        "url": (
            "https://public.ukp.informatik.tu-darmstadt.de/"
            "thakur/BEIR/datasets/scifact.zip"
        ),
        "query_seed": "semantic-search/plan-0011/use-case-0003/v1",
        "distractor_seed": (
            "semantic-search/plan-0011/use-case-0003/v1|distractors"
        ),
        "redistribution_allowed": True,
    },
}
QUERY_COUNT = 10
DISTRACTOR_COUNT = 20


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain an object")
    return value


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(),
        start=1,
    ):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            raise RuntimeError(f"Invalid JSON at {path}:{line_number}") from error
        rows.append(row)
    return rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Materialize a deterministic BEIR subset for Plan 0011."
    )
    parser.add_argument(
        "--case-id",
        choices=sorted(CASES),
        required=True,
    )
    parser.add_argument(
        "--download-dir",
        type=Path,
        required=True,
        help="External directory for BEIR source archives.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Corpus destination; NFCorpus is restricted to outside Git.",
    )
    return parser.parse_args()


def validate_paths(case_id: str, download_dir: Path, output: Path) -> tuple[Path, Path]:
    download = download_dir.expanduser().resolve()
    destination = output.expanduser().resolve()
    repository = REPOSITORY_ROOT.resolve()
    if download == repository or repository in download.parents:
        raise ValueError("download-dir must be outside the repository")
    if not CASES[case_id]["redistribution_allowed"]:
        if destination == repository or repository in destination.parents:
            raise ValueError(
                "NFCorpus content cannot be materialized inside the repository"
            )
    return download, destination


def ensure_archive(case_id: str, download_dir: Path) -> Path:
    case = CASES[case_id]
    download_dir.mkdir(parents=True, exist_ok=True)
    archive = download_dir / f"{case['dataset']}.zip"
    if not archive.exists():
        with urllib.request.urlopen(case["url"]) as response:
            archive.write_bytes(response.read())
    actual = md5_file(archive)
    if actual != case["archive_md5"]:
        raise RuntimeError(
            f"Archive MD5 mismatch: expected {case['archive_md5']}, got {actual}"
        )
    return archive


def extract_archive(case_id: str, archive: Path, download_dir: Path) -> Path:
    case = CASES[case_id]
    extracted = download_dir / f"{case['dataset']}-extracted"
    if extracted.exists():
        shutil.rmtree(extracted)
    with zipfile.ZipFile(archive) as source:
        source.extractall(extracted)
    dataset_dir = extracted / case["dataset"]
    required = (
        dataset_dir / "corpus.jsonl",
        dataset_dir / "queries.jsonl",
        dataset_dir / "qrels" / "test.tsv",
    )
    if not all(path.is_file() for path in required):
        raise RuntimeError(
            f"Unexpected {case['dataset']} archive structure under {extracted}"
        )
    return dataset_dir


def select_ids(values: list[str], seed: str, count: int) -> list[str]:
    return sorted(
        values,
        key=lambda value: (
            hashlib.sha256(f"{seed}|{value}".encode("utf-8")).hexdigest(),
            value,
        ),
    )[:count]


def safe_filename(doc_id: str) -> str:
    return f"{hashlib.sha256(doc_id.encode('utf-8')).hexdigest()[:20]}.txt"


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "".join(
            json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            for row in rows
        ),
        encoding="utf-8",
    )


def materialize(case_id: str, dataset_dir: Path, output: Path, archive: Path) -> dict:
    case = CASES[case_id]
    corpus_rows = load_jsonl(dataset_dir / "corpus.jsonl")
    query_rows = load_jsonl(dataset_dir / "queries.jsonl")
    corpus_by_id = {str(row["_id"]): row for row in corpus_rows}
    queries_by_id = {str(row["_id"]): row for row in query_rows}
    if len(corpus_by_id) != len(corpus_rows):
        raise RuntimeError("Duplicate document IDs in BEIR corpus")
    if len(queries_by_id) != len(query_rows):
        raise RuntimeError("Duplicate query IDs in BEIR queries")

    with (dataset_dir / "qrels" / "test.tsv").open(
        "r",
        encoding="utf-8",
        newline="",
    ) as stream:
        source_qrels = list(csv.DictReader(stream, delimiter="\t"))
    qrel_query_ids = sorted({row["query-id"] for row in source_qrels})
    selected_query_ids = select_ids(
        qrel_query_ids,
        case["query_seed"],
        QUERY_COUNT,
    )
    selected_set = set(selected_query_ids)
    selected_qrels = [
        row for row in source_qrels if row["query-id"] in selected_set
    ]
    relevant_doc_ids = {
        row["corpus-id"]
        for row in selected_qrels
        if int(row["score"]) > 0
    }
    judged_doc_ids = {row["corpus-id"] for row in selected_qrels}
    distractor_pool = sorted(set(corpus_by_id) - judged_doc_ids)
    distractor_ids = select_ids(
        distractor_pool,
        case["distractor_seed"],
        DISTRACTOR_COUNT,
    )
    selected_doc_ids = sorted(relevant_doc_ids | set(distractor_ids))
    if len(selected_doc_ids) != len(relevant_doc_ids) + len(distractor_ids):
        raise RuntimeError("Relevant and distractor selections overlap unexpectedly")

    output.mkdir(parents=True, exist_ok=True)
    corpus_dir = output / "corpus"
    if corpus_dir.exists():
        shutil.rmtree(corpus_dir)
    corpus_dir.mkdir()

    query_output = []
    qrel_output = []
    document_output = []
    for query_id in selected_query_ids:
        source = queries_by_id[query_id]
        query_output.append(
            {
                "query_id": query_id,
                "text": str(source["text"]),
                "source_split": "test",
                "source_record_id": query_id,
            }
        )
    for row in selected_qrels:
        relevance = int(row["score"])
        qrel_output.append(
            {
                "query_id": row["query-id"],
                "doc_id": row["corpus-id"],
                "relevance": relevance,
                "original_relevance": relevance,
                "label": "relevant" if relevance > 0 else "not_relevant",
                "source_relation": "BEIR qrels/test.tsv",
            }
        )

    for doc_id in selected_doc_ids:
        source = corpus_by_id[doc_id]
        text = str(source["text"]).encode("utf-8")
        filename = safe_filename(doc_id)
        (corpus_dir / filename).write_bytes(text)
        document_output.append(
            {
                "doc_id": doc_id,
                "filename": filename,
                "text_sha256": digest_bytes(text),
                "byte_length": len(text),
                "title_sha256": digest_bytes(
                    str(source.get("title") or "").encode("utf-8")
                ),
            }
        )

    queries_path = output / "queries.jsonl"
    qrels_path = output / "qrels.jsonl"
    write_jsonl(queries_path, query_output)
    write_jsonl(qrels_path, qrel_output)
    selected_ids_hash = digest_bytes(
        "\n".join(selected_query_ids).encode("utf-8")
    )
    metadata = {
        "schema_version": "1.0",
        "case_id": case_id,
        "stage": "constructed",
        "dataset": case["dataset"],
        "archive_md5": md5_file(archive),
        "archive_sha256": digest_bytes(archive.read_bytes()),
        "split": "test",
        "source_files": {
            "corpus_sha256": digest_bytes(
                (dataset_dir / "corpus.jsonl").read_bytes()
            ),
            "queries_sha256": digest_bytes(
                (dataset_dir / "queries.jsonl").read_bytes()
            ),
            "qrels_sha256": digest_bytes(
                (dataset_dir / "qrels" / "test.tsv").read_bytes()
            ),
        },
        "query_seed": case["query_seed"],
        "distractor_seed": case["distractor_seed"],
        "selected_query_ids": selected_query_ids,
        "selected_ids_sha256": selected_ids_hash,
        "selected_query_count": len(query_output),
        "selected_relevant_document_count": len(relevant_doc_ids),
        "selected_distractor_count": len(distractor_ids),
        "unique_document_count": len(document_output),
        "qrel_count": len(qrel_output),
        "queries_sha256": digest_bytes(queries_path.read_bytes()),
        "qrels_sha256": digest_bytes(qrels_path.read_bytes()),
        "documents": document_output,
        "judgment_policy": {
            "positive_qrel": "relevant",
            "zero_qrel": "not_relevant",
            "missing_pair": "unjudged",
        },
    }
    (output / "selection.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return metadata


def main() -> None:
    args = parse_args()
    download_dir, output = validate_paths(
        args.case_id,
        args.download_dir,
        args.output,
    )
    archive = ensure_archive(args.case_id, download_dir)
    dataset_dir = extract_archive(args.case_id, archive, download_dir)
    metadata = materialize(args.case_id, dataset_dir, output, archive)
    print(
        json.dumps(
            {
                "case_id": args.case_id,
                "output": str(output),
                "selected_query_count": metadata["selected_query_count"],
                "unique_document_count": metadata["unique_document_count"],
                "qrel_count": metadata["qrel_count"],
                "queries_sha256": metadata["queries_sha256"],
                "qrels_sha256": metadata["qrels_sha256"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
