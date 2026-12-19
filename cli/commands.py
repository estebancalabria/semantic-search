import math
import time
from collections.abc import Sequence

import typer

from cli.output import (
    quiet_external_loggers,
    synchronization_progress,
    write_about,
    write_error,
    write_intro,
    write_results,
    write_search_finished,
    write_search_started,
    write_status,
    write_verbose,
    write_version,
    write_warning,
)
from config import Config
from file_system import FileSystem


EmbeddingModel = None
IndexSynchronizer = None
SemanticSearch = None


app = typer.Typer(
    name="semantic-search",
    help="Local semantic document search.",
    no_args_is_help=False,
)


@app.command()
def cli(
    query: str | None = typer.Argument(
        None,
        metavar="CONSULTA",
        help="Consulta de búsqueda, o 'about' para información del programa.",
    ),
    path: str = typer.Option(
        ".",
        "--path",
        help="Carpeta raíz distinta del directorio actual.",
    ),
    recursive: bool = typer.Option(
        False,
        "--recursive",
        help="Incluye todas las subcarpetas.",
    ),
    max_depth: int | None = typer.Option(
        None,
        "--max-depth",
        help="Profundidad máxima de subcarpetas.",
    ),
    model: str | None = typer.Option(
        None,
        "--model",
        help="Modelo de embeddings a utilizar.",
    ),
    types: list[str] | None = typer.Option(
        None,
        "--type",
        help="Formato admitido; se puede repetir o separar con comas.",
    ),
    fast: bool = typer.Option(
        False,
        "--fast",
        help="Busca sobre el índice existente sin sincronizar.",
    ),
    min_score: float = typer.Option(
        0.0,
        "--min-score",
        help="Similitud mínima entre 0 y 1.",
    ),
    top: int | None = typer.Option(
        None,
        "--top",
        help="Cantidad máxima de documentos.",
    ),
    reindex: bool = typer.Option(
        False,
        "--reindex",
        help="Reconstruye el índice antes de buscar.",
    ),
    version: bool = typer.Option(
        False,
        "--version",
        help="Muestra la versión instalada.",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        help="Muestra diagnóstico y tiempos de ejecución.",
    ),
    show_chunks: bool = typer.Option(
        False,
        "--show-chunks",
        help="Muestra los fragmentos recuperados y su procedencia.",
    ),
) -> None:
    """Local semantic document search."""
    if version:
        write_version()
        return

    if query is None:
        write_intro()
        return

    if query == "about":
        write_about(Config())
        return

    _validate_cli_arguments(
        query,
        max_depth,
        model,
        min_score,
        top,
        fast,
        reindex,
    )
    write_status("Inicializando Semantic Search.")
    try:
        with quiet_external_loggers(verbose=verbose):
            config = Config()
            normalized_types = _normalize_types(types, config)

            if not fast:
                path_error = _validate_search_path(FileSystem(config), path)
                if path_error is not None:
                    write_error(path_error)
                    raise typer.Exit(code=1)

            selected_model = (
                config.get_default_model() if model is None else model.strip()
            )
            if verbose:
                write_verbose(f"Modelo: {selected_model}")
                write_verbose(
                    f"Alcance: ruta={path}, recursive={recursive}, "
                    f"max_depth={max_depth}, formatos={normalized_types or 'todos'}"
                )

            write_status("Cargando modelo de embeddings...")
            started = time.perf_counter()
            embedding_model = _get_embedding_model_class()(selected_model)
            write_status("Modelo listo.")
            if verbose:
                write_verbose(
                    "Modelo de embeddings inicializado en "
                    f"{time.perf_counter() - started:.2f} s."
                )

            if not fast:
                write_status("Iniciando sincronización.")
                started = time.perf_counter()
                synchronizer = _get_index_synchronizer_class()(
                    selected_model,
                    config.get_chunk_size(),
                    config.get_chunk_overlap(),
                    config,
                    embedding_model,
                )
                if verbose:
                    write_verbose(
                        "Sincronización inicializada en "
                        f"{time.perf_counter() - started:.2f} s."
                    )
                operation = (
                    synchronizer.reindex
                    if reindex
                    else synchronizer.synchronize
                )
                with synchronization_progress(verbose=verbose) as progress:
                    counters = operation(
                        path,
                        recursive=recursive,
                        max_depth=max_depth,
                        extensions=normalized_types,
                    )
                    progress.render_fallback(counters, reindex=reindex)
                if counters["files_failed"] > 0:
                    write_warning(counters["files_failed"])

            started = time.perf_counter()
            search = _get_semantic_search_class()(
                selected_model,
                config,
                embedding_model,
            )
            if verbose:
                write_verbose(
                    "Búsqueda semántica inicializada en "
                    f"{time.perf_counter() - started:.2f} s."
                )
            write_search_started()
            started = time.perf_counter()
            results = search.search(
                query,
                path,
                recursive=recursive,
                max_depth=max_depth,
                extensions=normalized_types,
                min_score=min_score,
                top=top,
            )
            write_search_finished(time.perf_counter() - started)
    except typer.Exit:
        raise
    except KeyboardInterrupt:
        raise typer.Exit(code=130)
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        write_error(str(error) or type(error).__name__)
        raise typer.Exit(code=1)

    write_results(results, show_chunks=show_chunks)


def _get_embedding_model_class() -> type:
    global EmbeddingModel
    if EmbeddingModel is None:
        from embedding_model import EmbeddingModel as embedding_model_class

        EmbeddingModel = embedding_model_class
    return EmbeddingModel


def _get_index_synchronizer_class() -> type:
    global IndexSynchronizer
    if IndexSynchronizer is None:
        from index_synchronizer import IndexSynchronizer as synchronizer_class

        IndexSynchronizer = synchronizer_class
    return IndexSynchronizer


def _get_semantic_search_class() -> type:
    global SemanticSearch
    if SemanticSearch is None:
        from semantic_search import SemanticSearch as semantic_search_class

        SemanticSearch = semantic_search_class
    return SemanticSearch


def _validate_cli_arguments(
    query: object,
    max_depth: object,
    model: object,
    min_score: object,
    top: object,
    fast: bool,
    reindex: bool,
) -> None:
    if not isinstance(query, str) or not query.strip():
        raise typer.BadParameter(
            "La consulta no puede estar vacía.",
            param_hint="CONSULTA",
        )
    if fast and reindex:
        raise typer.BadParameter(
            "No se pueden combinar --fast y --reindex.",
            param_hint="--fast/--reindex",
        )
    if max_depth is not None and (
        not isinstance(max_depth, int)
        or isinstance(max_depth, bool)
        or max_depth < 0
    ):
        raise typer.BadParameter(
            "Debe ser un entero mayor o igual a cero.",
            param_hint="--max-depth",
        )
    if model is not None and (
        not isinstance(model, str) or not model.strip()
    ):
        raise typer.BadParameter(
            "El modelo no puede estar vacío.",
            param_hint="--model",
        )
    if (
        not isinstance(min_score, (int, float))
        or isinstance(min_score, bool)
        or not math.isfinite(min_score)
        or not 0.0 <= min_score <= 1.0
    ):
        raise typer.BadParameter(
            "Debe ser un número finito entre 0 y 1.",
            param_hint="--min-score",
        )
    if top is not None and (
        not isinstance(top, int)
        or isinstance(top, bool)
        or top <= 0
    ):
        raise typer.BadParameter(
            "Debe ser un entero positivo.",
            param_hint="--top",
        )


def _normalize_types(
    values: Sequence[str] | None,
    config: Config,
) -> tuple[str, ...] | None:
    if values is None:
        return None

    normalized = []
    for value in values:
        if not isinstance(value, str):
            raise typer.BadParameter(
                "Los formatos deben ser cadenas.",
                param_hint="--type",
            )
        for item in value.split(","):
            extension = item.strip().lower().lstrip(".")
            if extension and extension not in normalized:
                normalized.append(extension)

    if not normalized:
        raise typer.BadParameter(
            "Debe indicar al menos un formato.",
            param_hint="--type",
        )

    supported = {
        extension.lstrip(".") for extension in config.get_supported_extensions()
    }
    unsupported = set(normalized) - supported
    if unsupported:
        raise typer.BadParameter(
            f"Formato(s) no admitidos: {', '.join(sorted(unsupported))}.",
            param_hint="--type",
        )
    return tuple(normalized)


def _validate_search_path(file_system: FileSystem, path: str) -> str | None:
    scan = file_system.list_files(
        path,
        recursive=False,
        max_depth=0,
        extensions=(),
    )
    for error in scan.errors:
        if error.reason == "not_found":
            return f"La ruta indicada no existe: {path}"
        if error.reason == "not_a_directory":
            return f"La ruta indicada no es un directorio: {path}"
    if not scan.is_complete:
        detail = scan.errors[0].detail if scan.errors else "recorrido incompleto"
        return f"No se pudo validar la ruta '{path}': {detail}"
    return None


def run() -> None:
    app(prog_name="semantic-search")
