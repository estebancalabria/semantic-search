import logging
from io import StringIO

from semantic_search import SearchFragment, SearchResult

from index_synchronizer import PROGRESS_LOGGER_NAME
from cli.output import (
    format_results,
    synchronization_progress,
    write_error,
    write_results,
    write_warning,
)


def _result(path: str, score: float, fragments: list[SearchFragment]) -> SearchResult:
    return SearchResult(path=path, score=score, fragments=fragments)


def test_format_results_preserves_order_metadata_and_complete_text() -> None:
    results = [
        _result(
            "/documents/manual.pdf",
            0.8912,
            [
                SearchFragment(
                    text="Fragmento completo de la página.",
                    score=0.8904,
                    chunk_index=1,
                    page=4,
                    slide=None,
                    section=None,
                )
            ],
        ),
        _result(
            "/documents/deck.pptx",
            0.7834,
            [
                SearchFragment(
                    text="Texto completo de la diapositiva.",
                    score=0.7812,
                    chunk_index=0,
                    page=None,
                    slide=7,
                    section="Resumen",
                )
            ],
        ),
    ]

    rendered = format_results(results)

    assert "manual.pdf" in rendered
    assert "/documents/manual.pdf" in rendered
    assert "0.891" in rendered
    assert "deck.pptx" in rendered
    assert "/documents/deck.pptx" in rendered
    assert "0.783" in rendered
    assert "Fragmento completo" not in rendered
    assert "Página" not in rendered

    with_chunks = format_results(results, show_chunks=True)
    assert "Fragmento completo de la página." in with_chunks
    assert "Página 4" in with_chunks
    assert "Texto completo de la diapositiva." in with_chunks
    assert "Diapositiva 7" in with_chunks
    assert "Sección Resumen" in with_chunks


def test_format_results_wraps_without_truncating_long_paths() -> None:
    path = "/" + "/".join(
        ["segmento-muy-largo-con-informacion"] * 8
    ) + "/manual-final.pdf"
    rendered = format_results(
        [_result(path, 0.9, [SearchFragment("Texto", 0.9, 0, None, None, None)])]
    )

    path_lines = []
    for line in rendered.splitlines():
        cells = line.split("│")
        if len(cells) >= 5 and cells[3].strip() != "Ruta completa":
            path_lines.append(cells[3].strip())
    assert path in "".join(path_lines)
    assert "…" not in rendered


def test_write_results_uses_stdout_and_exact_empty_message(capsys: object) -> None:
    write_results([])

    captured = capsys.readouterr()
    assert captured.out == "No se encontraron resultados.\n"
    assert captured.err == ""


def test_error_and_warning_use_stderr(capsys: object) -> None:
    write_error("No existe el directorio.")
    write_warning(2)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Error: No existe el directorio.\n"
        "Advertencia: 2 documento(s) no pudieron indexarse.\n"
    )


def test_progress_output_updates_during_synchronization() -> None:
    stream = StringIO()
    logger = logging.getLogger(PROGRESS_LOGGER_NAME)
    with synchronization_progress(stream=stream) as handler:
        logger.info(
            "synchronization_started",
            extra={
                "progress_event": "synchronization_started",
                "progress_fields": {"mode": "sync"},
            },
        )
        logger.info(
            "files_discovered",
            extra={
                "progress_event": "files_discovered",
                "progress_fields": {"detected": 2, "total": 2},
            },
        )
        for position, outcome in enumerate(("new", "unchanged"), start=1):
            logger.info(
                "file_started",
                extra={
                    "progress_event": "file_started",
                    "progress_fields": {
                        "path": f"/documents/{position}.txt",
                        "position": position,
                        "total": 2,
                    },
                },
            )
            logger.info(
                "file_finished",
                extra={
                    "progress_event": "file_finished",
                    "progress_fields": {
                        "path": f"/documents/{position}.txt",
                        "position": position,
                        "total": 2,
                        "outcome": outcome,
                    },
                },
            )
        logger.info(
            "synchronization_finished",
            extra={
                "progress_event": "synchronization_finished",
                "progress_fields": {
                    "success": True,
                    "counters": {
                        "files_scanned": 2,
                        "files_indexed": 1,
                        "files_deleted": 0,
                        "files_failed": 0,
                    },
                },
            },
        )

    rendered = stream.getvalue()
    assert handler.saw_event
    assert "Iniciando sincronización" in rendered
    assert "[1/2]" in rendered
    assert "[2/2]" in rendered
    assert "Nuevos" in rendered
    assert "Sin cambios" in rendered
    assert "Sincronización finalizada" in rendered
