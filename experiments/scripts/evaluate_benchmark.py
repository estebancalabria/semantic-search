#!/usr/bin/env python3
import argparse
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


STRATEGIES = ("R0", "R1", "R2")
METRICS = ("Precision@5", "Recall@5", "MRR@10", "nDCG@10")


def aggregate_score(scores: Sequence[float], strategy: str) -> float:
    if not scores:
        raise ValueError("A document must contain at least one chunk score")
    normalized = sorted((float(score) for score in scores), reverse=True)
    if any(not math.isfinite(score) for score in normalized):
        raise ValueError("Chunk scores must be finite")
    if strategy == "R0":
        return normalized[0]

    best = normalized[:3]
    if strategy == "R1":
        return sum(best) / len(best)
    if strategy == "R2":
        weights = (0.6, 0.3, 0.1)[: len(best)]
        return sum(
            score * weight for score, weight in zip(best, weights)
        ) / sum(weights)
    raise ValueError(f"Unsupported ranking strategy: {strategy}")


def rank_documents(
    candidates: Sequence[Mapping[str, Any]],
    strategy: str,
) -> list[dict[str, Any]]:
    ranked = []
    for candidate in candidates:
        doc_id = candidate.get("doc_id")
        chunk_scores = candidate.get("chunk_scores")
        if not isinstance(doc_id, str) or not doc_id:
            raise ValueError("candidate doc_id must be a non-empty string")
        if (
            isinstance(chunk_scores, (str, bytes))
            or not isinstance(chunk_scores, Sequence)
        ):
            raise ValueError(f"candidate '{doc_id}' must contain chunk_scores")
        ranked.append(
            {
                "doc_id": doc_id,
                "score": aggregate_score(chunk_scores, strategy),
                "chunk_count": len(chunk_scores),
                "chunk_scores": list(chunk_scores),
            }
        )
    ranked.sort(key=lambda item: (-item["score"], item["doc_id"]))
    return ranked


def ensure_complete_recovery(
    expected_doc_ids: Sequence[str],
    candidates: Sequence[Mapping[str, Any]],
) -> None:
    expected = list(expected_doc_ids)
    actual = [str(candidate.get("doc_id")) for candidate in candidates]
    if len(expected) != len(set(expected)):
        raise ValueError("Expected candidate IDs contain duplicates")
    if len(actual) != len(set(actual)):
        raise ValueError("Recovered candidate IDs contain duplicates")
    missing = sorted(set(expected) - set(actual))
    unexpected = sorted(set(actual) - set(expected))
    if missing or unexpected:
        raise RuntimeError(
            "Incomplete recovery: "
            f"missing={missing}, unexpected={unexpected}, "
            f"expected={len(expected)}, recovered={len(actual)}"
        )
    if any(not candidate.get("chunk_scores") for candidate in candidates):
        raise RuntimeError("Recovered candidate is missing chunk scores")


def validate_same_candidates(
    rankings: Mapping[str, Sequence[Mapping[str, Any]]],
) -> None:
    expected: tuple[tuple[str, int, tuple[float, ...]], ...] | None = None
    for strategy in STRATEGIES:
        if strategy not in rankings:
            raise ValueError(f"Missing ranking for strategy {strategy}")
        candidate_signature = tuple(
            sorted(
                (str(item["doc_id"]), int(item["chunk_count"]))
                + (tuple(float(score) for score in item["chunk_scores"]),)
                for item in rankings[strategy]
            )
        )
        if expected is None:
            expected = candidate_signature
        elif candidate_signature != expected:
            raise ValueError(
                f"Strategy {strategy} received a different candidate set"
            )


def calculate_metrics(
    ranking: Sequence[Mapping[str, Any]],
    qrels: Mapping[str, float],
) -> dict[str, float | int]:
    if any(not isinstance(relevance, (int, float)) for relevance in qrels.values()):
        raise ValueError("Qrels must contain numeric relevance values")

    ranked_ids = [str(item["doc_id"]) for item in ranking]
    relevant_ids = {
        doc_id for doc_id, relevance in qrels.items() if relevance > 0
    }
    judged_ids = set(qrels)
    top_five = ranked_ids[:5]
    top_ten = ranked_ids[:10]

    precision_at_five = len(set(top_five) & relevant_ids) / 5.0
    recall_at_five = (
        len(set(top_five) & relevant_ids) / len(relevant_ids)
        if relevant_ids
        else 0.0
    )
    reciprocal_rank = 0.0
    for position, doc_id in enumerate(top_ten, start=1):
        if doc_id in relevant_ids:
            reciprocal_rank = 1.0 / position
            break

    dcg = 0.0
    for position, doc_id in enumerate(top_ten, start=1):
        relevance = float(qrels.get(doc_id, 0))
        if relevance > 0:
            dcg += (2.0**relevance - 1.0) / math.log2(position + 1)
    ideal_relevance = sorted(
        (float(value) for value in qrels.values() if value > 0),
        reverse=True,
    )[:10]
    idcg = sum(
        (2.0**relevance - 1.0) / math.log2(position + 1)
        for position, relevance in enumerate(ideal_relevance, start=1)
    )
    ndcg_at_ten = dcg / idcg if idcg > 0 else 0.0

    judged_at_five = len(set(top_five) & judged_ids)
    judged_at_ten = len(set(top_ten) & judged_ids)
    unjudged_at_five = len(top_five) - judged_at_five
    unjudged_at_ten = len(top_ten) - judged_at_ten
    return {
        "Precision@5": precision_at_five,
        "Recall@5": recall_at_five,
        "MRR@10": reciprocal_rank,
        "nDCG@10": ndcg_at_ten,
        "JudgmentCoverage@5": judged_at_five / 5.0,
        "JudgmentCoverage@10": judged_at_ten / 10.0,
        "Unjudged@5": unjudged_at_five,
        "Unjudged@10": unjudged_at_ten,
        "RelevantCount": len(relevant_ids),
        "JudgedCount": len(judged_ids),
    }


def rank_and_evaluate(
    candidates: Sequence[Mapping[str, Any]],
    qrels: Mapping[str, float],
) -> dict[str, Any]:
    ensure_complete_recovery(
        [str(candidate["doc_id"]) for candidate in candidates],
        candidates,
    )
    rankings = {
        strategy: rank_documents(candidates, strategy)
        for strategy in STRATEGIES
    }
    validate_same_candidates(rankings)
    return {
        strategy: {
            "ranking": ranking,
            "metrics": calculate_metrics(ranking, qrels),
        }
        for strategy, ranking in rankings.items()
    }


def aggregate_summary(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (str(row["modality"]), str(row["strategy"]))
        grouped.setdefault(key, []).append(row)
    summary: dict[str, Any] = {
        "modalities": {},
        "warning": (
            "Metrics from controlled and global modalities are not directly "
            "comparable."
        ),
    }
    for (modality, strategy), strategy_rows in sorted(grouped.items()):
        modality_output = summary["modalities"].setdefault(modality, {})
        metric_output = {}
        for metric in (*METRICS, "JudgmentCoverage@5", "JudgmentCoverage@10"):
            values = [
                float(row["metrics"][metric])
                for row in strategy_rows
                if metric in row["metrics"]
            ]
            metric_output[metric] = sum(values) / len(values) if values else 0.0
        metric_output["Unjudged@5"] = sum(
            int(row["metrics"]["Unjudged@5"]) for row in strategy_rows
        )
        metric_output["Unjudged@10"] = sum(
            int(row["metrics"]["Unjudged@10"]) for row in strategy_rows
        )
        metric_output["query_count"] = len(strategy_rows)
        modality_output[strategy] = metric_output
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Calculate metrics for a completed benchmark ranking."
    )
    parser.add_argument("--per-query", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = [
        json.loads(line)
        for line in args.per_query.read_text(encoding="utf-8").splitlines()
        if line
    ]
    summary = aggregate_summary(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
