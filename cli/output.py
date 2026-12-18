import logging
import sys
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from importlib.metadata import version as package_version
from io import StringIO
from pathlib import Path
from typing import TextIO

import sqlite3
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text

from config import Config
from index_synchronizer import PROGRESS_LOGGER_NAME
from semantic_search import SearchResult


_EXTERNAL_LOGGERS = (
    "chromadb",
    "chromadb.telemetry",
    "huggingface_hub",
    "sentence_transformers",
    "transformers",
)


def format_results(
    results: Sequence[SearchResult],
    *,
    show_chunks: bool = False,
) -> str:
    if not results:
        return "No se encontraron resultados."

    buffer = StringIO()
    console = Console(
        file=buffer,
        width=120,
        color_system=None,
        force_terminal=False,
    )
    _render_results(console, results, show_chunks=show_chunks)
    return buffer.getvalue().rstrip()


def write_results(
    results: Sequence[SearchResult],
    stream: TextIO | None = None,
    *,
    show_chunks: bool = False,
) -> None:
    if not results:
        print("No se encontraron resultados.", file=stream or sys.stdout)
        return
    console = Console(file=stream or sys.stdout)
    _render_results(console, results, show_chunks=show_chunks)


def write_version(
    config: Config,
    model: str,
    stream: TextIO | None = None,
) -> None:
    console = Console(file=stream or sys.stdout)
    banner = Text("SEMANTIC SEARCH", style="bold cyan")
    console.print(Panel(banner, expand=False, border_style="cyan"))

    table = Table(show_header=False, box=None, pad_edge=False)
    table.add_column("Campo", style="bold")
    table.add_column("Valor", overflow="fold")
    table.add_row("Aplicación", "Semantic Search")
    table.add_row("Versión", package_version("semantic-search"))
    table.add_row("SQLite", sqlite3.sqlite_version)
    table.add_row("ChromaDB", package_version("chromadb"))
    table.add_row("Modelo", model)
    table.add_row("SQLite path", str(config.get_catalog_path(model)))
    table.add_row("ChromaDB path", str(config.get_vector_store_path(model)))
    console.print(table)


def write_error(message: str, stream: TextIO | None = None) -> None:
    _write_message("Error", message, "bold red", stream or sys.stderr)


def write_warning(failed: int, stream: TextIO | None = None) -> None:
    _write_message(
        "Advertencia",
        f"{failed} documento(s) no pudieron indexarse.",
        "bold yellow",
        stream or sys.stderr,
    )


def write_verbose(message: str, stream: TextIO | None = None) -> None:
    _write_message("Diagnóstico", message, "dim cyan", stream or sys.stderr)


def write_search_started(stream: TextIO | None = None) -> None:
    _write_message(
        "Búsqueda",
        "Iniciando búsqueda semántica.",
        "cyan",
        stream or sys.stderr,
    )


def write_search_finished(
    duration: float,
    stream: TextIO | None = None,
) -> None:
    _write_message(
        "Búsqueda",
        f"Búsqueda semántica finalizada en {_duration(duration)}.",
        "green",
        stream or sys.stderr,
    )


@contextmanager
def synchronization_progress(
    *,
    verbose: bool = False,
    stream: TextIO | None = None,
) -> Iterator["SynchronizationProgressHandler"]:
    logger = logging.getLogger(PROGRESS_LOGGER_NAME)
    handler = SynchronizationProgressHandler(
        stream=stream or sys.stderr,
        verbose=verbose,
    )
    logger.addHandler(handler)
    try:
        yield handler
    finally:
        logger.removeHandler(handler)
        handler.close()


@contextmanager
def quiet_external_loggers(*, verbose: bool) -> Iterator[None]:
    previous: list[tuple[logging.Logger, int]] = []
    if not verbose:
        for name in _EXTERNAL_LOGGERS:
            logger = logging.getLogger(name)
            previous.append((logger, logger.level))
            if logger.getEffectiveLevel() < logging.WARNING:
                logger.setLevel(logging.WARNING)
    try:
        yield
    finally:
        for logger, level in previous:
            logger.setLevel(level)


class SynchronizationProgressHandler(logging.Handler):
    def __init__(
        self,
        *,
        stream: TextIO,
        verbose: bool,
    ) -> None:
        super().__init__(level=logging.DEBUG)
        self.console = Console(file=stream)
        self.verbose = verbose
        self.saw_event = False
        self.categories = {
            "new": 0,
            "modified": 0,
            "unchanged": 0,
            "skipped": 0,
            "failed": 0,
            "reindexed": 0,
            "deleted": 0,
        }
        self._progress: Progress | None = None
        self._task_id: int | None = None

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._emit_safely(record)
        except Exception:
            pass

    def close(self) -> None:
        try:
            self._stop_progress()
        finally:
            super().close()

    def render_fallback(
        self,
        counters: Mapping[str, int],
        *,
        reindex: bool,
    ) -> None:
        if self.saw_event:
            return
        self.console.print(
            "[cyan]Sincronización iniciada.[/cyan] "
            f"Archivos detectados: [bold]{counters['files_scanned']}[/bold]"
        )
        self._render_summary(
            counters,
            categories={"reindexed": counters["files_indexed"]} if reindex else None,
        )

    def _emit_safely(self, record: logging.LogRecord) -> None:
        event = getattr(record, "progress_event", None)
        fields = getattr(record, "progress_fields", {})
        if not isinstance(event, str) or not isinstance(fields, Mapping):
            return
        self.saw_event = True

        if event == "synchronization_started":
            label = "reindexación" if fields.get("mode") == "reindex" else "sincronización"
            self.console.print(f"[bold cyan]Iniciando {label}.[/bold cyan]")
        elif event == "files_discovered":
            detected = _non_negative_int(fields.get("detected"), 0)
            total = _non_negative_int(fields.get("total"), detected)
            self.console.print(f"Archivos detectados: [bold]{detected}[/bold]")
            self._start_progress(total)
        elif event == "file_started":
            position = _non_negative_int(fields.get("position"), 0)
            total = _non_negative_int(fields.get("total"), 0)
            path = str(fields.get("path", ""))
            if self._progress is not None and self._task_id is not None:
                self._progress.update(
                    self._task_id,
                    description=f"Procesando {Path(path).name}",
                )
            else:
                self.console.print(
                    f"[{position}/{total}] Procesando: [bold]{Path(path).name}[/bold]"
                )
        elif event == "stage_started" and self.verbose:
            self._render_stage(fields, finished=False)
        elif event == "stage_finished" and self.verbose:
            self._render_stage(fields, finished=True)
        elif event == "file_finished":
            outcome = str(fields.get("outcome", "unchanged"))
            if outcome in self.categories:
                self.categories[outcome] += 1
            if self._progress is not None and self._task_id is not None:
                self._progress.advance(self._task_id)
            else:
                position = _non_negative_int(fields.get("position"), 0)
                total = _non_negative_int(fields.get("total"), 0)
                self.console.print(
                    f"[{position}/{total}] Finalizado: {Path(str(fields.get('path', ''))).name} "
                    f"({self._outcome_label(outcome)})"
                )
        elif event == "file_deleted":
            self.categories["deleted"] += 1
        elif event == "synchronization_finished":
            self._stop_progress()
            if bool(fields.get("success")):
                counters = fields.get("counters")
                if isinstance(counters, Mapping):
                    self._render_summary(counters)
            else:
                self.console.print(
                    "[bold yellow]Sincronización interrumpida.[/bold yellow]"
                )

    def _start_progress(self, total: int) -> None:
        self._stop_progress()
        if not self.console.is_terminal or total <= 0:
            return
        self._progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=self.console,
            transient=True,
        )
        self._progress.start()
        self._task_id = self._progress.add_task("Procesando documentos", total=total)

    def _stop_progress(self) -> None:
        if self._progress is not None:
            try:
                self._progress.stop()
            finally:
                self._progress = None
                self._task_id = None

    def _render_stage(
        self,
        fields: Mapping[str, object],
        *,
        finished: bool,
    ) -> None:
        stage = self._stage_label(str(fields.get("stage", "")))
        name = Path(str(fields.get("path", ""))).name
        if finished:
            status = "completado" if fields.get("success") else "falló"
            count = fields.get("count")
            suffix = f", {count} elemento(s)" if count is not None else ""
            duration = float(fields.get("duration") or 0.0)
            self.console.print(
                f"[dim]{stage}: {name} — {status}{suffix} en "
                f"{_duration(duration)}[/dim]"
            )
        else:
            self.console.print(f"[dim]{stage}: {name}[/dim]")

    def _render_summary(
        self,
        counters: Mapping[str, int],
        *,
        categories: Mapping[str, int] | None = None,
    ) -> None:
        values = dict(self.categories)
        if categories is not None:
            for key, value in categories.items():
                if key in values:
                    values[key] = value
        table = Table(title="Resumen de sincronización", box=None)
        table.add_column("Resultado")
        table.add_column("Cantidad", justify="right")
        rows = (
            ("Detectados", counters.get("files_scanned", 0)),
            ("Nuevos", values["new"]),
            ("Modificados", values["modified"]),
            ("Reconstruidos", values["reindexed"]),
            ("Sin cambios", values["unchanged"]),
            ("Omitidos", values["skipped"]),
            ("Fallidos", counters.get("files_failed", values["failed"])),
            ("Eliminados", counters.get("files_deleted", values["deleted"])),
        )
        for label, value in rows:
            if label in {"Detectados", "Fallidos", "Eliminados"} or value:
                table.add_row(label, str(value))
        self.console.print(table)
        self.console.print(
            "[green]Sincronización finalizada.[/green]"
        )

    @staticmethod
    def _outcome_label(outcome: str) -> str:
        return {
            "new": "nuevo",
            "modified": "modificado",
            "unchanged": "sin cambios",
            "skipped": "omitido",
            "failed": "fallido",
            "reindexed": "reconstruido",
        }.get(outcome, outcome)

    @staticmethod
    def _stage_label(stage: str) -> str:
        return {
            "extraction": "Extracción",
            "chunking": "Generación de chunks",
            "embeddings": "Generación de embeddings",
            "index_update": "Actualización del índice",
        }.get(stage, stage)


def _render_results(
    console: Console,
    results: Sequence[SearchResult],
    *,
    show_chunks: bool,
) -> None:
    table = Table(title="Resultados", show_lines=False)
    table.add_column("#", justify="right", style="bold cyan", no_wrap=True)
    table.add_column("Archivo", style="bold")
    table.add_column("Ruta completa", overflow="fold")
    table.add_column("Similitud", justify="right", no_wrap=True)

    for position, result in enumerate(results, start=1):
        table.add_row(
            str(position),
            Path(result.path).name,
            result.path,
            f"{result.score:.3f}",
        )
    console.print(table)

    if not show_chunks:
        return

    for position, result in enumerate(results, start=1):
        content = Table.grid(padding=(0, 1))
        content.add_column(style="bold")
        content.add_column()
        for fragment_position, fragment in enumerate(result.fragments, start=1):
            origin = []
            if fragment.page is not None:
                origin.append(f"Página {fragment.page}")
            if fragment.slide is not None:
                origin.append(f"Diapositiva {fragment.slide}")
            if fragment.section is not None:
                origin.append(f"Sección {fragment.section}")
            origin_text = " · ".join(origin) if origin else "Sin procedencia"
            content.add_row(
                f"Fragmento {fragment_position}",
                f"{origin_text} · Similitud {fragment.score:.3f}\n{fragment.text}",
            )
        console.print(
            Panel(
                content,
                title=f"Resultado {position} · {Path(result.path).name}",
                subtitle=result.path,
                expand=False,
            )
        )


def _write_message(
    label: str,
    message: str,
    style: str,
    stream: TextIO,
) -> None:
    Console(file=stream).print(Text.assemble((f"{label}: ", style), message))


def _duration(value: float) -> str:
    return f"{value:.2f} s"


def _non_negative_int(value: object, default: int) -> int:
    return value if isinstance(value, int) and value >= 0 else default
