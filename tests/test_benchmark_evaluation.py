import hashlib
import json
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from experiments.scripts.compare_runs import compare_same_run
from experiments.scripts.evaluate_benchmark import (
    aggregate_score,
    aggregate_summary,
    calculate_metrics,
    ensure_complete_recovery,
    rank_and_evaluate,
    rank_documents,
    validate_same_candidates,
)


def test_ranking_strategies_use_plan_0010_formulas() -> None:
    scores = [0.9, 0.6, 0.3, 0.0]

    assert aggregate_score(scores, "R0") == 0.9
    assert aggregate_score(scores, "R1") == pytest.approx(0.6)
    assert aggregate_score(scores, "R2") == pytest.approx(0.75)


def test_rank_documents_uses_doc_id_for_ties() -> None:
    ranking = rank_documents(
        [
            {"doc_id": "doc-b", "chunk_scores": [0.8]},
            {"doc_id": "doc-a", "chunk_scores": [0.8]},
        ],
        "R0",
    )

    assert [item["doc_id"] for item in ranking] == ["doc-a", "doc-b"]


def test_metrics_distinguish_relevant_non_relevant_and_unjudged() -> None:
    ranking = [
        {"doc_id": "relevant-a"},
        {"doc_id": "explicit-zero"},
        {"doc_id": "relevant-b"},
        {"doc_id": "unjudged-a"},
        {"doc_id": "unjudged-b"},
        {"doc_id": "other"},
    ]
    metrics = calculate_metrics(
        ranking,
        {"relevant-a": 1, "explicit-zero": 0, "relevant-b": 1},
    )

    assert metrics["Precision@5"] == pytest.approx(0.4)
    assert metrics["Recall@5"] == 1.0
    assert metrics["MRR@10"] == 1.0
    assert metrics["JudgmentCoverage@5"] == pytest.approx(0.6)
    assert metrics["JudgmentCoverage@10"] == pytest.approx(0.3)
    assert metrics["Unjudged@5"] == 2
    assert metrics["Unjudged@10"] == 3


def test_ndcg_supports_graduated_relevance() -> None:
    ranking = [
        {"doc_id": "grade-1"},
        {"doc_id": "grade-2"},
    ]
    metrics = calculate_metrics(ranking, {"grade-1": 1, "grade-2": 2})
    expected = (
        1.0 / math.log2(2) + 3.0 / math.log2(3)
    ) / (3.0 / math.log2(2) + 1.0 / math.log2(3))

    assert metrics["nDCG@10"] == pytest.approx(expected)


def test_mrr_uses_a_ten_result_cutoff() -> None:
    ranking = [
        {"doc_id": f"unjudged-{position}"}
        for position in range(1, 11)
    ] + [{"doc_id": "relevant"}]

    assert calculate_metrics(ranking, {"relevant": 1})["MRR@10"] == 0.0


def test_all_strategies_receive_identical_candidates() -> None:
    candidates = [
        {"doc_id": "doc-a", "chunk_scores": [0.9, 0.3]},
        {"doc_id": "doc-b", "chunk_scores": [0.8, 0.7]},
    ]
    evaluated = rank_and_evaluate(candidates, {"doc-a": 1})

    validate_same_candidates(
        {
            strategy: evaluated[strategy]["ranking"]
            for strategy in ("R0", "R1", "R2")
        }
    )
    for strategy in ("R0", "R1", "R2"):
        assert {
            item["doc_id"] for item in evaluated[strategy]["ranking"]
        } == {"doc-a", "doc-b"}


def test_incomplete_recovery_is_rejected() -> None:
    with pytest.raises(RuntimeError, match="Incomplete recovery"):
        ensure_complete_recovery(
            ["doc-a", "doc-b"],
            [{"doc_id": "doc-a", "chunk_scores": [0.5]}],
        )


def test_candidate_with_no_chunks_is_rejected() -> None:
    with pytest.raises(RuntimeError, match="missing chunk scores"):
        ensure_complete_recovery(
            ["doc-a"],
            [{"doc_id": "doc-a", "chunk_scores": []}],
        )


def test_summary_keeps_modalities_separate() -> None:
    rows = [
        {
            "modality": "controlled",
            "strategy": "R0",
            "metrics": {
                "Precision@5": 0.2,
                "Recall@5": 0.5,
                "MRR@10": 1.0,
                "nDCG@10": 0.8,
                "JudgmentCoverage@5": 0.4,
                "JudgmentCoverage@10": 0.2,
                "Unjudged@5": 3,
                "Unjudged@10": 8,
            },
        },
        {
            "modality": "global",
            "strategy": "R0",
            "metrics": {
                "Precision@5": 0.0,
                "Recall@5": 0.0,
                "MRR@10": 0.0,
                "nDCG@10": 0.0,
                "JudgmentCoverage@5": 0.0,
                "JudgmentCoverage@10": 0.0,
                "Unjudged@5": 5,
                "Unjudged@10": 10,
            },
        },
    ]

    summary = aggregate_summary(rows)

    assert set(summary["modalities"]) == {"controlled", "global"}
    assert summary["modalities"]["controlled"]["R0"]["Precision@5"] == 0.2
    assert summary["modalities"]["global"]["R0"]["Precision@5"] == 0.0


def test_stage_two_selection_integrity() -> None:
    case_root = (
        Path(__file__).resolve().parents[1]
        / "experiments"
        / "use-case-0001"
    )
    selection_path = case_root / "selection.json"
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    manifest = json.loads((case_root / "manifest.json").read_text(encoding="utf-8"))

    assert len(selection["selected_query_ids"]) == 20
    assert len(selection["controlled"]) == 20
    assert len(selection["documents"]) == 300
    assert selection["qrel_count"] == 40
    assert all(
        view["candidate_count"] == 15
        for view in selection["controlled"]
    )
    assert all(
        len(view["relevant_doc_ids"]) == 2
        for view in selection["controlled"]
    )
    assert hashlib.sha256(selection_path.read_bytes()).hexdigest() == (
        manifest["selection"]["selection_file_sha256"]
    )
    assert not any("text" in document for document in selection["documents"])


def test_same_run_comparison_is_reproducible(tmp_path: Path) -> None:
    rows = []
    for strategy in ("R0", "R1", "R2"):
        rows.append(
            {
                "modality": "controlled",
                "strategy": strategy,
                "query_id": "query-1",
                "ranking": [
                    {
                        "doc_id": "doc-a",
                        "score": 0.9,
                        "chunk_count": 1,
                        "chunk_scores": [0.9],
                    }
                ],
                "metrics": {
                    "Precision@5": 0.2,
                    "Recall@5": 1.0,
                    "MRR@10": 1.0,
                    "nDCG@10": 1.0,
                },
            }
        )
    (tmp_path / "per_query.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )

    first = compare_same_run(tmp_path)
    second = compare_same_run(tmp_path)

    assert first == second
    assert first["modalities"]["controlled"]["R1"]["improved_queries"] == 0
    assert first["modalities"]["controlled"]["R2"]["regressed_queries"] == 0
