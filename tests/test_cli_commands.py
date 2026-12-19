import math
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from typer.testing import CliRunner

import cli.commands as commands
from config import Config
from file_system import FileScanResult, FileSystemError
from semantic_search import SearchFragment, SearchResult


runner = CliRunner()


class FakeConfig(Config):
    instances: list["FakeConfig"] = []

    def __init__(self) -> None:
        super().__init__(storage_path=Path.cwd() / "test-storage")
        type(self).instances.append(self)


class FakeFileSystem:
    constructed = 0
    scan_result: FileScanResult | None = None
    calls: list[tuple[object, bool, int | None, object]] = []

    def __init__(self, config: Config) -> None:
        type(self).constructed += 1
        self.config = config

    def list_files(
        self,
        path: object,
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: object = None,
    ) -> FileScanResult:
        type(self).calls.append((path, recursive, max_depth, extensions))
        return type(self).scan_result or FileScanResult([], [], True)


class FakeSynchronizer:
    instances: list["FakeSynchronizer"] = []
    counters = {
        "files_scanned": 1,
        "files_indexed": 1,
        "files_deleted": 0,
        "files_failed": 0,
    }
    error: BaseException | None = None

    def __init__(
        self,
        model: str,
        chunk_size: int,
        chunk_overlap: int,
        config: Config | None = None,
        embedding_model: object | None = None,
    ) -> None:
        self.model = model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.config = config
        self.embedding_model = embedding_model
        self.synchronize_calls: list[tuple[object, bool, int | None, object]] = []
        self.reindex_calls: list[tuple[object, bool, int | None, object]] = []
        type(self).instances.append(self)

    def synchronize(
        self,
        path: object,
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: object = None,
    ) -> dict[str, int]:
        self.synchronize_calls.append((path, recursive, max_depth, extensions))
        if type(self).error is not None:
            raise type(self).error
        return dict(type(self).counters)

    def reindex(
        self,
        path: object,
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: object = None,
    ) -> dict[str, int]:
        self.reindex_calls.append((path, recursive, max_depth, extensions))
        if type(self).error is not None:
            raise type(self).error
        return dict(type(self).counters)


class FakeSearch:
    instances: list["FakeSearch"] = []
    results: list[SearchResult] = []
    error: BaseException | None = None

    def __init__(
        self,
        model: str,
        config: Config | None = None,
        embedding_model: object | None = None,
    ) -> None:
        self.model = model
        self.config = config
        self.embedding_model = embedding_model
        self.calls: list[dict[str, object]] = []
        type(self).instances.append(self)

    def search(
        self,
        prompt: str,
        path: object,
        recursive: bool = False,
        max_depth: int | None = None,
        extensions: object = None,
        min_score: float = 0.0,
        top: int | None = None,
    ) -> list[SearchResult]:
        self.calls.append(
            {
                "prompt": prompt,
                "path": path,
                "recursive": recursive,
                "max_depth": max_depth,
                "extensions": extensions,
                "min_score": min_score,
                "top": top,
            }
        )
        if type(self).error is not None:
            raise type(self).error
        return list(type(self).results)


class FakeEmbeddingModel:
    instances: list["FakeEmbeddingModel"] = []

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        type(self).instances.append(self)

    def get_model_name(self) -> str:
        return self.model_name


@pytest.fixture(autouse=True)
def fake_components(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[None]:
    FakeConfig.instances = []
    FakeFileSystem.constructed = 0
    FakeFileSystem.scan_result = None
    FakeFileSystem.calls = []
    FakeSynchronizer.instances = []
    FakeSynchronizer.counters = {
        "files_scanned": 1,
        "files_indexed": 1,
        "files_deleted": 0,
        "files_failed": 0,
    }
    FakeSynchronizer.error = None
    FakeSearch.instances = []
    FakeSearch.results = [
        SearchResult(
            path="/documents/result.txt",
            score=0.9,
            fragments=[
                SearchFragment(
                    text="Resultado encontrado.",
                    score=0.9,
                    chunk_index=0,
                    page=None,
                    slide=None,
                    section=None,
                )
            ],
        )
    ]
    FakeSearch.error = None
    FakeEmbeddingModel.instances = []
    monkeypatch.setattr(commands, "Config", FakeConfig)
    monkeypatch.setattr(commands, "FileSystem", FakeFileSystem)
    monkeypatch.setattr(commands, "EmbeddingModel", FakeEmbeddingModel)
    monkeypatch.setattr(commands, "IndexSynchronizer", FakeSynchronizer)
    monkeypatch.setattr(commands, "SemanticSearch", FakeSearch)
    yield


def test_cli_001_help_does_not_construct_components() -> None:
    result = runner.invoke(commands.app, ["--help"])

    assert result.exit_code == 0
    for option in (
        "CONSULTA",
        "--path",
        "--recursive",
        "--max-depth",
        "--model",
        "--type",
        "--fast",
        "--min-score",
        "--top",
        "--reindex",
        "--version",
        "--verbose",
        "--show-chunks",
        "about",
    ):
        assert option.lower() in result.stdout.lower()
    assert FakeConfig.instances == []
    assert FakeFileSystem.constructed == 0


def test_cli_002_no_arguments_is_informative_and_side_effect_free() -> None:
    result = runner.invoke(commands.app, [])

    assert result.exit_code == 0
    assert "Semantic Search 0.0.1" in result.stdout
    assert "Local semantic document search from the command line" in result.stdout
    assert "Esteban Calabria" in result.stdout
    assert "semantic-search --help" in result.stdout
    assert FakeConfig.instances == []
    assert FakeSynchronizer.instances == []
    assert FakeSearch.instances == []
    assert FakeEmbeddingModel.instances == []


def test_cli_003_basic_search_uses_defaults_and_shared_config() -> None:
    result = runner.invoke(commands.app, ["consulta exacta"])

    assert result.exit_code == 0
    messages = (
        "Inicializando Semantic Search.",
        "Cargando modelo de embeddings...",
        "Modelo listo.",
        "Iniciando sincronización.",
        "Iniciando búsqueda semántica.",
    )
    assert result.stderr.startswith(messages[0] + "\n")
    positions = [result.stderr.index(message) for message in messages]
    assert positions == sorted(positions)
    assert all(result.stderr.count(message) == 1 for message in messages)
    assert len(FakeConfig.instances) == 1
    synchronizer = FakeSynchronizer.instances[0]
    search = FakeSearch.instances[0]
    assert synchronizer.config is FakeConfig.instances[0]
    assert search.config is FakeConfig.instances[0]
    assert len(FakeEmbeddingModel.instances) == 1
    assert synchronizer.embedding_model is FakeEmbeddingModel.instances[0]
    assert search.embedding_model is FakeEmbeddingModel.instances[0]
    assert synchronizer.synchronize_calls == [(".", False, None, None)]
    assert search.calls[0] == {
        "prompt": "consulta exacta",
        "path": ".",
        "recursive": False,
        "max_depth": None,
        "extensions": None,
        "min_score": 0.0,
        "top": None,
    }
    assert "Resultados" in result.stdout
    assert "result.txt" in result.stdout
    assert "/documents/result.txt" in result.stdout
    assert "Resultado encontrado." not in result.stdout


@pytest.mark.parametrize(
    ("arguments", "recursive", "max_depth"),
    [
        (["consulta", "--recursive"], True, None),
        (["consulta", "--recursive", "--max-depth", "2"], True, 2),
        (["consulta", "--max-depth", "1"], False, 1),
    ],
)
def test_cli_004_scope_and_depth_are_preserved(
    arguments: list[str],
    recursive: bool,
    max_depth: int | None,
) -> None:
    result = runner.invoke(commands.app, arguments)

    assert result.exit_code == 0
    synchronizer_call = FakeSynchronizer.instances[0].synchronize_calls[0]
    search_call = FakeSearch.instances[0].calls[0]
    assert synchronizer_call[1:3] == (recursive, max_depth)
    assert (search_call["recursive"], search_call["max_depth"]) == (
        recursive,
        max_depth,
    )


@pytest.mark.parametrize(
    "types",
    [
        ["--type", "pdf", "--type", "docx"],
        ["--type", "pdf,docx"],
        ["--type", "pdf, docx"],
    ],
)
def test_cli_005_types_are_repeated_and_comma_separated(types: list[str]) -> None:
    result = runner.invoke(commands.app, ["consulta", *types])

    assert result.exit_code == 0
    expected = ("pdf", "docx")
    assert FakeSynchronizer.instances[0].synchronize_calls[0][3] == expected
    assert FakeSearch.instances[0].calls[0]["extensions"] == expected


def test_cli_005_rejects_empty_and_unsupported_types() -> None:
    empty = runner.invoke(commands.app, ["consulta", "--type", ","])
    unsupported = runner.invoke(commands.app, ["consulta", "--type", "csv"])

    assert empty.exit_code == 2
    assert unsupported.exit_code == 2
    assert FakeSynchronizer.instances == []


def test_cli_006_model_and_config_are_shared() -> None:
    result = runner.invoke(
        commands.app,
        ["consulta", "--model", "custom-model"],
    )

    assert result.exit_code == 0
    assert FakeSynchronizer.instances[0].model == "custom-model"
    assert FakeSearch.instances[0].model == "custom-model"
    assert FakeSynchronizer.instances[0].config is FakeSearch.instances[0].config


def test_cli_006_rejects_empty_model() -> None:
    result = runner.invoke(commands.app, ["consulta", "--model", "  "])

    assert result.exit_code == 2
    assert FakeSynchronizer.instances == []


def test_cli_007_fast_skips_synchronizer_and_file_system() -> None:
    result = runner.invoke(
        commands.app,
        ["consulta", "--fast", "--path", "missing"],
    )

    assert result.exit_code == 0
    assert FakeSynchronizer.instances == []
    assert FakeFileSystem.constructed == 0
    assert FakeSearch.instances[0].calls[0]["path"] == "missing"
    assert "Iniciando sincronización." not in result.stderr
    assert "Iniciando búsqueda semántica." in result.stderr


def test_cli_008_reindex_does_not_synchronize() -> None:
    result = runner.invoke(commands.app, ["consulta", "--reindex"])

    assert result.exit_code == 0
    synchronizer = FakeSynchronizer.instances[0]
    assert synchronizer.reindex_calls == [(".", False, None, None)]
    assert synchronizer.synchronize_calls == []
    assert result.stderr.count("Iniciando sincronización.") == 1


def test_cli_009_fast_reindex_is_rejected_before_components() -> None:
    result = runner.invoke(
        commands.app,
        ["consulta", "--fast", "--reindex", "--path", "missing"],
    )

    assert result.exit_code == 2
    assert FakeConfig.instances == []
    assert FakeFileSystem.constructed == 0
    assert FakeSynchronizer.instances == []
    assert FakeSearch.instances == []


def test_cli_010_score_and_top_are_preserved() -> None:
    result = runner.invoke(
        commands.app,
        ["consulta", "--min-score", "0.6", "--top", "10"],
    )

    assert result.exit_code == 0
    assert FakeSearch.instances[0].calls[0]["min_score"] == 0.6
    assert FakeSearch.instances[0].calls[0]["top"] == 10


@pytest.mark.parametrize("value", ["-0.1", "1.1", "nan", "inf", "-inf"])
def test_cli_010_rejects_invalid_scores(value: str) -> None:
    result = runner.invoke(
        commands.app,
        ["consulta", "--min-score", value],
    )

    assert result.exit_code == 2
    assert FakeConfig.instances == []


@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_cli_010_rejects_invalid_top(value: str) -> None:
    result = runner.invoke(commands.app, ["consulta", "--top", value])

    assert result.exit_code == 2
    assert FakeConfig.instances == []


@pytest.mark.parametrize("value", ["-1", "abc"])
def test_cli_011_rejects_invalid_depth(value: str) -> None:
    result = runner.invoke(
        commands.app,
        ["consulta", "--max-depth", value],
    )

    assert result.exit_code == 2
    assert FakeConfig.instances == []


def test_cli_012_operational_sync_error_has_code_one() -> None:
    FakeSynchronizer.error = RuntimeError("storage unavailable")

    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "storage unavailable" in result.stderr
    assert FakeSearch.instances == []


def test_cli_013_busy_index_is_operational_error() -> None:
    FakeSynchronizer.error = RuntimeError("Synchronization is already running")

    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 1
    assert "already running" in result.stderr


def test_cli_013_pending_journal_is_operational_error() -> None:
    FakeSearch.error = RuntimeError("pending synchronization journal")

    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 1
    assert "pending synchronization journal" in result.stderr


def test_cli_014_model_error_is_not_empty_result() -> None:
    FakeSearch.error = RuntimeError("Could not load embedding model")

    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 1
    assert "Could not load embedding model" in result.stderr
    assert "No se encontraron resultados." not in result.stdout


def test_cli_015_output_has_scores_and_provenance() -> None:
    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 0
    assert "Similitud" in result.stdout
    assert "0.900" in result.stdout
    assert "result.txt" in result.stdout
    assert "Resultado encontrado." not in result.stdout


def test_cli_016_multiple_fragments_keep_delivered_order() -> None:
    FakeSearch.results = [
        SearchResult(
            path="/documents/guide.md",
            score=0.95,
            fragments=[
                SearchFragment("Segundo", 0.95, 2, None, None, "Guía"),
                SearchFragment("Primero", 0.8, 0, None, None, "Guía"),
            ],
        )
    ]

    result = runner.invoke(commands.app, ["consulta", "--show-chunks"])

    assert result.exit_code == 0
    assert result.stdout.count("guide.md") >= 2
    assert result.stdout.index("Segundo") < result.stdout.index(
        "Primero"
    )
    assert result.stdout.count("Sección Guía") == 2


def test_cli_017_no_results_is_success() -> None:
    FakeSearch.results = []

    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 0
    assert result.stdout == "No se encontraron resultados.\n"
    assert "Iniciando sincronización." in result.stderr
    assert "Iniciando búsqueda semántica" in result.stderr


def test_cli_018_does_not_reapply_top_or_order() -> None:
    FakeSearch.results = [
        SearchResult("/z.txt", 0.8, [SearchFragment("Z", 0.8, 0, None, None, None)]),
        SearchResult("/a.txt", 0.7, [SearchFragment("A", 0.7, 0, None, None, None)]),
    ]

    result = runner.invoke(commands.app, ["consulta", "--top", "1"])

    assert result.exit_code == 0
    assert result.stdout.index("/z.txt") < result.stdout.index("/a.txt")
    assert result.stdout.count("/z.txt") == 1
    assert result.stdout.count("/a.txt") == 1


def test_cli_019_keyboard_interrupt_has_code_130() -> None:
    FakeSynchronizer.error = KeyboardInterrupt()

    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 130
    assert result.stdout == ""
    assert result.stderr.startswith("Inicializando Semantic Search.\n")
    assert "Cargando modelo de embeddings..." in result.stderr


def test_cli_022_warning_does_not_interrupt_search(capsys: object) -> None:
    FakeSynchronizer.counters["files_failed"] = 2

    result = runner.invoke(commands.app, ["consulta"])

    assert result.exit_code == 0
    assert "result.txt" in result.stdout
    assert "Advertencia: 2 documento(s) no pudieron indexarse." in result.stderr
    assert len(FakeSearch.instances[0].calls) == 1


@pytest.mark.parametrize(
    ("reason", "detail"),
    [
        ("not_found", "The requested path does not exist"),
        ("not_a_directory", "The requested path is not a directory"),
    ],
)
def test_cli_023_invalid_directory_stops_before_components(
    reason: str,
    detail: str,
) -> None:
    FakeFileSystem.scan_result = FileScanResult(
        [],
        [FileSystemError("target", reason, detail)],
        False,
    )

    result = runner.invoke(commands.app, ["consulta", "--path", "target"])

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "target" in result.stderr
    assert FakeSynchronizer.instances == []
    assert FakeSearch.instances == []


def test_cli_024_fast_does_not_preflight_physical_path() -> None:
    FakeFileSystem.scan_result = FileScanResult(
        [],
        [
            FileSystemError(
                "target",
                "not_found",
                "The requested path does not exist",
            )
        ],
        False,
    )

    result = runner.invoke(
        commands.app,
        ["consulta", "--path", "target", "--fast"],
    )

    assert result.exit_code == 0
    assert FakeFileSystem.calls == []
    assert FakeFileSystem.constructed == 0


def test_cli_version_is_early_and_side_effect_free() -> None:
    storage = Path.cwd() / "test-storage"
    result = runner.invoke(
        commands.app,
        ["--version", "--model", "organization/model"],
    )

    assert result.exit_code == 0
    assert result.stdout.strip() == "Semantic Search 0.0.1"
    assert FakeConfig.instances == []
    assert FakeFileSystem.constructed == 0
    assert FakeSynchronizer.instances == []
    assert FakeSearch.instances == []
    assert FakeEmbeddingModel.instances == []
    assert not storage.exists()


def test_cli_verbose_and_show_chunks_are_independent() -> None:
    verbose = runner.invoke(commands.app, ["consulta", "--verbose"])

    assert verbose.exit_code == 0
    assert "Diagnóstico:" in verbose.stderr
    assert "Resultado encontrado." not in verbose.stdout

    chunks = runner.invoke(
        commands.app,
        ["consulta", "--show-chunks"],
    )

    assert chunks.exit_code == 0
    assert "Resultados" in chunks.stdout
    assert "Resultado encontrado." in chunks.stdout
    assert "Diagnóstico:" not in chunks.stderr

    combined = runner.invoke(
        commands.app,
        ["consulta", "--verbose", "--show-chunks"],
    )

    assert combined.exit_code == 0
    assert "Diagnóstico:" in combined.stderr
    assert "Resultado encontrado." in combined.stdout
    assert len(FakeSearch.instances[-1].calls) == 1


def test_informative_commands_do_not_resolve_heavy_components() -> None:
    version = runner.invoke(commands.app, ["--version"])
    help_result = runner.invoke(commands.app, ["--help"])
    intro = runner.invoke(commands.app, [])

    assert version.exit_code == 0
    assert help_result.exit_code == 0
    assert intro.exit_code == 0
    assert FakeEmbeddingModel.instances == []
    assert FakeSynchronizer.instances == []
    assert FakeSearch.instances == []


def test_cli_about_displays_package_information_without_heavy_components() -> None:
    result = runner.invoke(commands.app, ["about"])

    assert result.exit_code == 0
    for expected in (
        "Semantic Search",
        "0.0.1",
        "Local semantic document search from the command line",
        "Esteban Calabria",
        "https://github.com/estebancalabria/semantic-search",
        "pdf, docx, pptx, md, txt",
        "intfloat/multilingual-e5-small",
        "MIT",
    ):
        assert expected in result.stdout
    assert len(FakeConfig.instances) == 1
    assert FakeFileSystem.constructed == 0
    assert FakeEmbeddingModel.instances == []
    assert FakeSynchronizer.instances == []
    assert FakeSearch.instances == []
