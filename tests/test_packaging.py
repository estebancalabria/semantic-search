import os
import subprocess
import sys
import sysconfig
from importlib.metadata import entry_points, metadata, version
from pathlib import Path


def test_console_script_is_registered() -> None:
    scripts = {
        entry.name: entry.value
        for entry in entry_points(group="console_scripts")
        if entry.dist and entry.dist.name == "semantic-search-cli"
    }

    assert scripts == {"semantic-search": "app:main"}


def test_console_script_help_runs_outside_repository(tmp_path: Path) -> None:
    scripts_path = Path(sysconfig.get_path("scripts"))
    executable = scripts_path / (
        "semantic-search.exe" if os.name == "nt" else "semantic-search"
    )

    result = subprocess.run(
        [str(executable), "--help"],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "semantic-search" in result.stdout
    assert "Local semantic document search." in result.stdout


def test_console_script_version_is_real_and_side_effect_free(
    tmp_path: Path,
) -> None:
    scripts_path = Path(sysconfig.get_path("scripts"))
    executable = scripts_path / (
        "semantic-search.exe" if os.name == "nt" else "semantic-search"
    )
    external = tmp_path / "external"
    storage = tmp_path / "storage"
    external.mkdir()
    environment = os.environ.copy()
    environment["LOCALAPPDATA"] = str(storage)

    result = subprocess.run(
        [str(executable), "--version", "--model", "organization/model"],
        cwd=external,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "Semantic Search 0.0.1"
    assert version("semantic-search-cli") == "0.0.1"
    assert not storage.exists()


def test_help_and_version_do_not_import_heavy_modules(tmp_path: Path) -> None:
    script = """
import sys
from typer.testing import CliRunner
from cli.commands import app

runner = CliRunner()
version = runner.invoke(app, ["--version"])
help_result = runner.invoke(app, ["--help"])
intro = runner.invoke(app, [])
about = runner.invoke(app, ["about"])
forbidden = {
    "chromadb",
    "embedding_model",
    "index_synchronizer",
    "semantic_search",
    "sentence_transformers",
    "torch",
    "transformers",
}.intersection(sys.modules)
assert version.exit_code == 0
assert help_result.exit_code == 0
assert intro.exit_code == 0
assert about.exit_code == 0
assert not forbidden, sorted(forbidden)
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr


def test_package_metadata_is_complete() -> None:
    package = metadata("semantic-search-cli")

    assert package["Version"] == "0.0.1"
    assert package["Summary"] == (
        "Local semantic document search from the command line"
    )
    assert package["Author"] == "Esteban Calabria"
    assert package["License-Expression"] == "MIT"
    urls = package.get_all("Project-URL") or []
    assert "Repository, https://github.com/estebancalabria/semantic-search" in urls
    assert (
        "Issues, https://github.com/estebancalabria/semantic-search/issues"
        in urls
    )
