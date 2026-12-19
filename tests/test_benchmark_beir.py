import hashlib
import json
from pathlib import Path

import pytest

from experiments.scripts.materialize_beir import CASES, select_ids, validate_paths


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("case_id", "expected_documents", "expected_qrels"),
    (
        ("use-case-0002", 292, 309),
        ("use-case-0003", 30, 10),
    ),
)
def test_beir_selection_integrity(
    case_id: str,
    expected_documents: int,
    expected_qrels: int,
) -> None:
    case_root = REPOSITORY_ROOT / "experiments" / case_id
    selection_path = case_root / "selection.json"
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    manifest = json.loads((case_root / "manifest.json").read_text(encoding="utf-8"))

    assert selection["case_id"] == case_id
    assert len(selection["selected_query_ids"]) == 10
    assert len(selection["documents"]) == expected_documents
    assert selection["qrel_count"] == expected_qrels
    assert selection["selected_ids_sha256"] == hashlib.sha256(
        "\n".join(selection["selected_query_ids"]).encode("utf-8")
    ).hexdigest()
    assert hashlib.sha256(selection_path.read_bytes()).hexdigest() == (
        manifest["selection"]["selection_file_sha256"]
    )


def test_scifact_versioned_corpus_hashes_are_valid() -> None:
    case_root = REPOSITORY_ROOT / "experiments" / "use-case-0003"
    selection = json.loads(
        (case_root / "selection.json").read_text(encoding="utf-8")
    )

    files = list((case_root / "corpus").glob("*.txt"))
    assert len(files) == 30
    for document in selection["documents"]:
        path = case_root / "corpus" / document["filename"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == (
            document["text_sha256"]
        )


def test_nfcorpus_cannot_materialize_inside_repository(tmp_path: Path) -> None:
    external = tmp_path / "sources"
    with pytest.raises(ValueError, match="cannot be materialized inside"):
        validate_paths(
            "use-case-0002",
            external,
            REPOSITORY_ROOT / "experiments" / "use-case-0002" / "corpus",
        )


def test_deterministic_selection_matches_frozen_ids() -> None:
    for case_id in CASES:
        case_root = REPOSITORY_ROOT / "experiments" / case_id
        selection = json.loads(
            (case_root / "selection.json").read_text(encoding="utf-8")
        )
        selected = selection["selected_query_ids"]
        shuffled = sorted(reversed(selected))
        assert select_ids(
            shuffled,
            CASES[case_id]["query_seed"],
            10,
        ) == selected
