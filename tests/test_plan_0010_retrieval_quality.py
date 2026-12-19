import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

from catalog.tracked_files import FileCatalog
from config import Config
from document_processing.document_processor import DocumentProcessor
from document_processing.text_chunker import TextChunker
from document_processing.text_cleaner import TextCleaner
from document_processing.txt_processor import TxtProcessor
from embedding_model import EmbeddingModel
from index_synchronizer import IndexSynchronizer
from models.chunk_model import ChunkModel
from models.file_model import FileModel
from semantic_search import SearchResult, SemanticSearch
from vector_store import VectorStore


@dataclass(frozen=True)
class BenchmarkQuery:
    query: str
    relevant: frozenset[str]
    language: str
    length: str


def _test_vector(text: str) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return [
        digest[0] / 255,
        digest[1] / 255,
        digest[2] / 255,
        1.0,
    ]


def test_chromadb_exact_retrieval_after_reopen_updates_and_deletes(
    tmp_path: Path,
) -> None:
    config = Config(storage_path=tmp_path / "storage")
    model = "diagnostic-model"
    documents = tmp_path / "documents"
    chunks = []
    for index in range(809):
        path = documents / f"document-{index:04d}.txt"
        chunks.append(
            ChunkModel(
                id=f"chunk-{index:04d}",
                file_path=str(path.resolve()),
                text=f"Documento diagnóstico número {index}.",
                chunk_index=0,
                page=None,
                slide=None,
                embedding=_test_vector(str(index)),
            )
        )

    first = VectorStore(model, config)
    for start in range(0, len(chunks), 32):
        first.add_chunks(chunks[start : start + 32])

    reopened = VectorStore(model, config)
    paths = [chunk.file_path for chunk in chunks]
    filters = {"file_paths": paths}
    for position in range(12):
        result = reopened.search([1.0, 0.0, 0.0, 0.0], 809, filters)
        assert len(result) == 809
        assert len({chunk.id for chunk, _ in result}) == 809

        if position % 3 == 0:
            changed = chunks[position]
            reopened.delete_by_file(changed.file_path)
            reopened.add_chunks([changed])
        if position % 3 == 1:
            reopened.add_chunks([chunks[position]])

    diagnostics = reopened.retrieval_diagnostics(
        filters,
        [chunk.id for chunk in chunks[:-1]],
    )
    assert diagnostics["filtered_chunk_count"] == 809
    assert diagnostics["missing_count"] == 1
    assert diagnostics["missing_ids"] == [chunks[-1].id]

    catalog = FileCatalog(model, config)
    for chunk in chunks:
        catalog.save_indexed(
            FileModel(
                path=chunk.file_path,
                dir=str(Path(chunk.file_path).parent),
                ext=".txt",
                size=1,
                mtime=1.0,
                hash="0" * 64,
                chunk_count=1,
                status="ok",
                reason=None,
                detail=None,
                indexed_at="2026-01-01T00:00:00+00:00",
            )
        )
    catalog.close()

    class DiagnosticQueryModel:
        @staticmethod
        def get_model_name() -> str:
            return model

        @staticmethod
        def encode(text: str, input_type: str = "query") -> list[float]:
            return [1.0, 0.0, 0.0, 0.0]

    semantic_search = SemanticSearch(
        model,
        config,
        DiagnosticQueryModel(),
    )
    complete_search = semantic_search._vector_store.search

    def incomplete_search(
        embedding: list[float],
        top: int,
        filters: dict[str, object],
    ) -> list[tuple[ChunkModel, float]]:
        return complete_search(embedding, top, filters)[:-1]

    semantic_search._vector_store.search = incomplete_search
    try:
        semantic_search.search("diagnóstico", documents, recursive=True)
    except RuntimeError as error:
        message = str(error)
        assert "expected 809 chunks, received 808" in message
        assert "filtered=809" in message
        assert "unique=808" in message
        assert "missing=1" in message
    else:
        raise AssertionError("Expected incomplete retrieval to fail explicitly")


def test_document_quality_evaluation_preserves_each_stage(
    tmp_path: Path,
) -> None:
    path = tmp_path / "document.md"
    text = (
        "# Evaluación\n\n"
        "| Campo | Valor |\n| --- | --- |\n| Tipo | medicina |\n\n"
        "```python\nprint('auto-\nmatización')\n```\n\n"
        "Una palabra muy larga \uf003 y  espacios. "
        "Contenido adicional para provocar un corte.\n"
    ) + ("texto continuo " * 90)
    path.write_text(text, encoding="utf-8")

    raw_unit = TxtProcessor().extract(str(path))[0]
    extracted = str(raw_unit["text"])
    cleaned = TextCleaner().clean(extracted)
    chunks = DocumentProcessor(100, 15).process(str(path.resolve()))
    stored = VectorStore(
        "document-diagnostic",
        Config(storage_path=tmp_path / "storage"),
    )
    for chunk in chunks:
        chunk.embedding = _test_vector(chunk.text)
    stored.add_chunks(chunks)
    stored_chunks = stored.search(
        _test_vector("evaluación"),
        len(chunks),
        {"file_path": str(path.resolve())},
    )
    overlap_text = "alpha beta gamma delta epsilon zeta eta theta"
    overlap_chunks = TextChunker(20, 5).split(
        overlap_text,
        {"file_path": str((tmp_path / "overlap.txt").resolve())},
    )

    by_index = sorted(
        (chunk for chunk, _ in stored_chunks),
        key=lambda chunk: chunk.chunk_index,
    )
    report = {
        "raw_length": len(extracted),
        "clean_length": len(cleaned),
        "chunks": len(chunks),
        "private_character_survives_cleaning": "\uf003" in cleaned,
        "line_break_hyphen_survives_cleaning": "auto-\nmatización" in cleaned,
        "approved_hyphenation_repaired": "automatización" in cleaned,
        "overlap_can_start_inside_word": overlap_chunks[2].text.startswith(
            "silon"
        ),
        "table_delimiters_survive_cleaning": "| Campo | Valor |" in cleaned,
        "code_fence_survives_cleaning": "```python" in cleaned,
        "stored_text_matches_chunk_text": [chunk.text for chunk in by_index]
        == [chunk.text for chunk in chunks],
        "source_metadata_preserved": all(
            chunk.section == "Evaluación" for chunk in chunks
        ),
    }
    print(f"DOCUMENT_STAGE_REPORT={json.dumps(report, ensure_ascii=True)}")

    assert extracted == path.read_bytes().decode("utf-8")
    assert report["private_character_survives_cleaning"]
    assert not report["line_break_hyphen_survives_cleaning"]
    assert report["approved_hyphenation_repaired"]
    assert report["overlap_can_start_inside_word"]
    assert report["stored_text_matches_chunk_text"]
    assert [chunk.chunk_index for chunk in by_index] == list(
        range(len(chunks))
    )


def _benchmark_documents() -> dict[str, str]:
    return {
        "medicina-breve.txt": (
            "La medicina preventiva estudia vacunas, diagnóstico temprano y "
            "tratamiento de enfermedades. Los profesionales clínicos protegen la "
            "salud de los pacientes."
        ),
        "senado-breve.txt": (
            "Transcript of a Senate presentation in English. The senator explains "
            "that legislation should use evidence and public health data."
        ),
        "power-automate-guia.txt": (
            "Power Automate automatiza aprobaciones, notificaciones, conexiones con "
            "Microsoft 365 y flujos empresariales. Un flujo de aprobación puede "
            "enviar solicitudes y esperar una respuesta."
        ),
        "machine-learning.txt": (
            "Machine learning systems learn from examples. Models identify patterns "
            "in training data to predict classes and future values."
        ),
        "software-architecture.txt": (
            "Software architecture separates file access, persistence, domain models "
            "and command-line presentation into focused modules."
        ),
        "ciencia-distractor.txt": (
            "La ciencia de datos estudia información estadística, visualizaciones y "
            "análisis exploratorio. Los algoritmos pueden describir tendencias sin "
            "tratar pacientes."
        ),
        "oficina-distractor.txt": (
            "Microsoft 365 incluye aplicaciones de oficina, documentos, hojas de "
            "cálculo y automatización administrativa general."
        ),
        "documento-extenso.txt": "\n\n".join(
            (
                f"Sección {index}. Infrastructure reports, observability dashboards "
                "and operational logs describe systems at scale without changing the "
                "meaning of medical, legislative or automation documents."
            )
            for index in range(500)
        ),
    }


def _benchmark_queries() -> list[BenchmarkQuery]:
    return [
        BenchmarkQuery(
            "medicina",
            frozenset({"medicina-breve.txt"}),
            "es",
            "brief",
        ),
        BenchmarkQuery(
            "¿Cómo se previenen y diagnostican enfermedades?",
            frozenset({"medicina-breve.txt"}),
            "es",
            "brief",
        ),
        BenchmarkQuery(
            "senado",
            frozenset({"senado-breve.txt"}),
            "es",
            "brief",
        ),
        BenchmarkQuery(
            "Quiero la transcripción de la presentación del Senado",
            frozenset({"senado-breve.txt"}),
            "es",
            "brief",
        ),
        BenchmarkQuery(
            "Power Automate",
            frozenset({"power-automate-guia.txt"}),
            "en",
            "brief",
        ),
        BenchmarkQuery(
            "How can I automate approval requests and notifications?",
            frozenset({"power-automate-guia.txt"}),
            "en",
            "brief",
        ),
        BenchmarkQuery(
            "How do systems predict classes from training examples?",
            frozenset({"machine-learning.txt"}),
            "en",
            "brief",
        ),
        BenchmarkQuery(
            "¿Cómo separar archivos, persistencia y presentación en módulos?",
            frozenset({"software-architecture.txt"}),
            "es",
            "medium",
        ),
        BenchmarkQuery(
            "¿Qué analiza datos estadísticos y visualizaciones?",
            frozenset({"ciencia-distractor.txt"}),
            "es",
            "medium",
        ),
        BenchmarkQuery(
            "What do infrastructure observability dashboards report?",
            frozenset({"documento-extenso.txt"}),
            "en",
            "long",
        ),
    ]


def _aggregate_scores(
    fragments: list[object],
    strategy: str,
) -> float:
    scores = sorted(
        (float(fragment.score) for fragment in fragments),
        reverse=True,
    )
    if strategy == "R0":
        return scores[0]
    best = scores[:3]
    if strategy == "R1":
        return sum(best) / len(best)
    if strategy == "R2":
        weights = [0.6, 0.3, 0.1][: len(best)]
        return sum(score * weight for score, weight in zip(best, weights)) / sum(
            weights
        )
    raise ValueError(strategy)


def _rank_results(
    results: list[SearchResult],
    strategy: str,
) -> list[tuple[str, float]]:
    ranked = [
        (Path(result.path).name, _aggregate_scores(result.fragments, strategy))
        for result in results
    ]
    return sorted(ranked, key=lambda value: (-value[1], value[0]))


def _metrics(
    rankings: dict[str, list[tuple[str, float]]],
    queries: list[BenchmarkQuery],
) -> dict[str, object]:
    recalls_at_one = []
    recalls_at_five = []
    reciprocal_ranks = []
    positions = []
    for query in queries:
        names = [name for name, _ in rankings[query.query]]
        position = next(
            (
                index
                for index, name in enumerate(names, start=1)
                if name in query.relevant
            ),
            len(names) + 1,
        )
        positions.append(position)
        recalls_at_one.append(float(position == 1))
        recalls_at_five.append(float(position <= 5))
        reciprocal_ranks.append(1.0 / position if position <= len(names) else 0.0)
    return {
        "recall_at_1": sum(recalls_at_one) / len(queries),
        "recall_at_5": sum(recalls_at_five) / len(queries),
        "mrr": sum(reciprocal_ranks) / len(queries),
        "mean_expected_position": sum(positions) / len(positions),
    }


def test_plan_0010_retrieval_benchmark_uses_real_embeddings(
    tmp_path: Path,
) -> None:
    root = tmp_path / "benchmark"
    root.mkdir()
    documents = _benchmark_documents()
    for name, text in documents.items():
        (root / name).write_text(text, encoding="utf-8")

    config = Config(storage_path=tmp_path / "storage")
    embedding_model = EmbeddingModel(Config.DEFAULT_MODEL)
    synchronizer = IndexSynchronizer(
        Config.DEFAULT_MODEL,
        config.get_chunk_size(),
        config.get_chunk_overlap(),
        config,
        embedding_model,
    )
    counters = synchronizer.synchronize(root)
    search = SemanticSearch(
        Config.DEFAULT_MODEL,
        config,
        embedding_model,
    )
    queries = _benchmark_queries()
    raw_results = {
        query.query: search.search(
            query.query,
            root,
            recursive=True,
            min_score=0.0,
            top=len(documents),
        )
        for query in queries
    }
    rankings = {
        strategy: {
            query: _rank_results(results, strategy)
            for query, results in raw_results.items()
        }
        for strategy in ("R0", "R1", "R2")
    }
    metrics = {
        strategy: _metrics(strategy_rankings, queries)
        for strategy, strategy_rankings in rankings.items()
    }
    by_language = {
        language: {
            strategy: _metrics(
                strategy_rankings,
                [query for query in queries if query.language == language],
            )
            for strategy, strategy_rankings in rankings.items()
        }
        for language in ("es", "en")
    }
    by_length = {
        length: {
            strategy: _metrics(
                strategy_rankings,
                [query for query in queries if query.length == length],
            )
            for strategy, strategy_rankings in rankings.items()
        }
        for length in ("brief", "medium", "long")
    }
    per_query = {}
    for query in queries:
        per_query[query.query] = {
            strategy: {
                "expected": sorted(query.relevant),
                "ranking": [
                    {"document": name, "score": score}
                    for name, score in rankings[strategy][query.query][:5]
                ],
                "expected_position": next(
                    (
                        index
                        for index, (name, _) in enumerate(
                            rankings[strategy][query.query],
                            start=1,
                        )
                        if name in query.relevant
                    ),
                    len(documents) + 1,
                ),
            }
            for strategy in ("R0", "R1", "R2")
        }
    score_groups = {
        query.query: {
            "r0_first": rankings["R0"][query.query][0][1],
            "r0_fifth": rankings["R0"][query.query][4][1],
            "r0_tenth": rankings["R0"][query.query][
                min(9, len(rankings["R0"][query.query]) - 1)
            ][1],
        }
        for query in queries
    }
    report = {
        "documents": len(documents),
        "chunks": sum(
            len(result.fragments)
            for result in next(iter(raw_results.values()))
        ),
        "long_document_chunks": next(
            result.fragments.__len__()
            for query_results in raw_results.values()
            for result in query_results
            if Path(result.path).name == "documento-extenso.txt"
        ),
        "metrics": metrics,
        "deltas_vs_r0": {
            strategy: {
                metric: value - metrics["R0"][metric]
                for metric, value in strategy_metrics.items()
                if isinstance(value, float)
            }
            for strategy, strategy_metrics in metrics.items()
            if strategy != "R0"
        },
        "by_language": by_language,
        "by_length": by_length,
        "per_query": per_query,
        "score_distribution": score_groups,
        "production_strategy": "R0",
    }
    print(f"BENCHMARK_REPORT={json.dumps(report, ensure_ascii=True, sort_keys=True)}")

    assert counters["files_indexed"] == len(documents)
    assert report["long_document_chunks"] > 100
    assert all(
        math.isfinite(metrics[strategy]["recall_at_5"])
        and 0.0 <= metrics[strategy]["recall_at_5"] <= 1.0
        for strategy in ("R0", "R1", "R2")
    )
    assert all(
        math.isfinite(metrics[strategy]["mrr"])
        and 0.0 <= metrics[strategy]["mrr"] <= 1.0
        for strategy in ("R0", "R1", "R2")
    )
    assert all(
        result.score
        == max(fragment.score for fragment in result.fragments)
        for results in raw_results.values()
        for result in results
    )
