#!/usr/bin/env python3
import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


METRICS = ("Precision@5", "Recall@5", "MRR@10", "nDCG@10")


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def load_per_query(run_dir: Path) -> list[dict[str, Any]]:
    path = run_dir / "per_query.jsonl"
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]
    required = {"modality", "strategy", "query_id", "metrics"}
    if any(not required.issubset(row) for row in rows):
        raise ValueError(f"{path} contains an invalid per-query row")
    return rows


def indexed_rows(
    rows: Sequence[Mapping[str, Any]],
) -> dict[tuple[str, str, str], Mapping[str, Any]]:
    output = {}
    for row in rows:
        key = (
            str(row["modality"]),
            str(row["query_id"]),
            str(row["strategy"]),
        )
        if key in output:
            raise ValueError(f"Duplicate per-query row for {key}")
        output[key] = row
    return output


def compare_same_run(
    run_dir: Path,
) -> dict[str, Any]:
    indexed = indexed_rows(load_per_query(run_dir))
    output: dict[str, Any] = {
        "comparison_type": "strategies_within_run",
        "baseline_strategy": "R0",
        "modalities": {},
    }
    for modality in sorted({key[0] for key in indexed}):
        modality_output = output["modalities"].setdefault(modality, {})
        for strategy in ("R1", "R2"):
            metrics = {metric: [] for metric in METRICS}
            query_deltas = []
            for candidate_modality, query_id, candidate_strategy in sorted(indexed):
                if (
                    candidate_modality != modality
                    or candidate_strategy != strategy
                ):
                    continue
                baseline = indexed[(modality, query_id, "R0")]
                candidate = indexed[(modality, query_id, strategy)]
                per_query = {}
                for metric in METRICS:
                    delta = (
                        float(candidate["metrics"][metric])
                        - float(baseline["metrics"][metric])
                    )
                    per_query[metric] = delta
                    metrics[metric].append(delta)
                query_deltas.append(
                    {
                        "query_id": query_id,
                        "metric_deltas": per_query,
                        "baseline_top_doc_ids": [
                            item["doc_id"] for item in baseline["ranking"][:5]
                        ],
                        "candidate_top_doc_ids": [
                            item["doc_id"] for item in candidate["ranking"][:5]
                        ],
                    }
                )
            modality_output[strategy] = {
                "mean_metric_deltas": {
                    metric: sum(values) / len(values) if values else 0.0
                    for metric, values in metrics.items()
                },
                "improved_queries": sum(
                    1
                    for row in query_deltas
                    if sum(row["metric_deltas"].values()) > 0
                ),
                "regressed_queries": sum(
                    1
                    for row in query_deltas
                    if sum(row["metric_deltas"].values()) < 0
                ),
                "unchanged_queries": sum(
                    1
                    for row in query_deltas
                    if sum(row["metric_deltas"].values()) == 0
                ),
                "queries": query_deltas,
            }
    return output


def compare_two_runs(
    baseline_dir: Path,
    candidate_dir: Path,
) -> dict[str, Any]:
    baseline = indexed_rows(load_per_query(baseline_dir))
    candidate = indexed_rows(load_per_query(candidate_dir))
    common = sorted(set(baseline) & set(candidate))
    baseline_only = sorted(set(baseline) - set(candidate))
    candidate_only = sorted(set(candidate) - set(baseline))
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for key in common:
        modality, query_id, strategy = key
        metric_deltas = {
            metric: float(candidate[key]["metrics"][metric])
            - float(baseline[key]["metrics"][metric])
            for metric in METRICS
        }
        grouped.setdefault((modality, strategy), []).append(
            {
                "query_id": query_id,
                "metric_deltas": metric_deltas,
                "rank_changed": [
                    item["doc_id"] for item in candidate[key]["ranking"]
                ]
                != [
                    item["doc_id"] for item in baseline[key]["ranking"]
                ],
            }
        )

    comparisons = {}
    for (modality, strategy), rows in sorted(grouped.items()):
        comparisons.setdefault(modality, {})[strategy] = {
            "mean_metric_deltas": {
                metric: sum(row["metric_deltas"][metric] for row in rows)
                / len(rows)
                for metric in METRICS
            },
            "rank_changed_queries": sum(row["rank_changed"] for row in rows),
            "query_count": len(rows),
            "queries": rows,
        }
    return {
        "comparison_type": "runs",
        "modalities": comparisons,
        "baseline_only": [
            {"modality": key[0], "query_id": key[1], "strategy": key[2]}
            for key in baseline_only
        ],
        "candidate_only": [
            {"modality": key[0], "query_id": key[1], "strategy": key[2]}
            for key in candidate_only
        ],
        "warning": (
            "Controlled and global results remain separated and are not "
            "directly compared."
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare benchmark strategies or two Plan 0011 runs."
    )
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--baseline-run", type=Path)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_dir = args.run.expanduser().resolve()
    if not run_dir.is_dir():
        raise ValueError(f"Run directory does not exist: {run_dir}")
    if args.baseline_run is None:
        comparison = compare_same_run(run_dir)
        default_output = run_dir / "strategy_comparison.json"
    else:
        comparison = compare_two_runs(
            args.baseline_run.expanduser().resolve(),
            run_dir,
        )
        default_output = run_dir / "run_comparison.json"
    output = (args.output or default_output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output": str(output),
                "comparison_type": comparison["comparison_type"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
